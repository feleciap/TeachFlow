import { useState } from 'react'
import { getHomework } from '../api/learning'
import { getMyStudents, listStudents } from '../api/people'
import {
  createBooking,
  getAvailability,
  getBookings,
  getDaysOff,
  getLessons,
  setBookingStatus,
} from '../api/schedule'
import { useAuth } from '../auth/useAuth'
import { Calendar, type DayMark } from '../components/Calendar'
import { ClientDayPanel } from '../components/ClientDayPanel'
import { StaffDayPanel } from '../components/StaffDayPanel'
import { Storefront } from '../components/Storefront'
import { dateOf, monthRange, toDateKey } from '../dates'
import { useLoad } from '../hooks/useLoad'
import { useI18n } from '../i18n/useI18n'
import { useOptionalWorkspace } from '../workspace/useWorkspace'
import type {
  Booking,
  BookingStatus,
  DayOff,
  HomeworkStaff,
  Lesson,
  PublicSlot,
  StudentBrief,
} from '../types'

type View =
  | {
      kind: 'staff'
      lessons: Lesson[]
      daysOff: DayOff[]
      homework: HomeworkStaff[]
      students: StudentBrief[]
    }
  | { kind: 'client'; slots: Record<string, PublicSlot[]>; bookings: Booking[]; students: StudentBrief[]; childOnly: boolean }

// Эти статусы на календаре не отмечаем: место снова свободно.
const HIDDEN_ON_CALENDAR: BookingStatus[] = ['declined', 'cancelled']

/** slug: код учителя для гостя. Вошедший человек берёт учителя из выбранного пространства. */
export function ScheduleScreen({
  onLogin,
  slug,
  storefront = true,
}: {
  onLogin?: () => void
  slug?: string
  storefront?: boolean
}) {
  const { user } = useAuth()
  const { t } = useI18n()
  const workspace = useOptionalWorkspace()
  const userId = user?.id ?? null
  const staff = workspace?.isStaff ?? false
  const teacherSlug = workspace?.current?.slug ?? slug ?? ''

  const [cursor, setCursor] = useState(() => {
    const now = new Date()

    return { year: now.getFullYear(), month: now.getMonth() }
  })
  const [selected, setSelected] = useState(() => toDateKey(new Date()))

  const { from, to } = monthRange(cursor.year, cursor.month)

  const view = useLoad<View>(async () => {
    if (staff) {
      const [lessons, daysOff, homework, students] = await Promise.all([
        getLessons(from, to),
        getDaysOff(from, to),
        getHomework(from, to),
        listStudents(),
      ])

      return { kind: 'staff', lessons, daysOff, homework, students }
    }

    const [availability, bookings, mine] = await Promise.all([
      getAvailability(teacherSlug, from, to),
      userId === null ? Promise.resolve<Booking[]>([]) : getBookings(from, to),
      userId === null ? Promise.resolve(null) : getMyStudents(),
    ])

    return {
      kind: 'client',
      slots: Object.fromEntries(availability.days.map((day) => [day.date, day.slots])),
      bookings,
      students: mine?.students ?? [],
      childOnly: mine?.child_only ?? false,
    }
  }, `${from}|${to}|${userId ?? 'guest'}|${staff}|${teacherSlug}`)

  const data = view.data

  const marks: Record<string, DayMark | undefined> = {}

  if (data?.kind === 'staff') {
    for (const lesson of data.lessons) {
      if (lesson.cancelled) continue

      const day = dateOf(lesson.start)
      const mark = marks[day] ?? { free: false, bookings: 0 }

      marks[day] = {
        ...mark,
        free: mark.free || lesson.seats_left > 0,
        bookings: mark.bookings + lesson.bookings.length,
      }
    }

    for (const item of data.daysOff) {
      marks[item.day] = { free: false, bookings: 0, off: true }
    }
  }

  if (data?.kind === 'client') {
    for (const [day, slots] of Object.entries(data.slots)) {
      marks[day] = { free: slots.length > 0, bookings: 0 }
    }

    for (const booking of data.bookings) {
      if (HIDDEN_ON_CALENDAR.includes(booking.status)) continue

      const day = dateOf(booking.start)
      const mark = marks[day] ?? { free: false, bookings: 0 }

      marks[day] = { ...mark, bookings: mark.bookings + 1 }
    }
  }

  function changeMonth(delta: number) {
    const next = new Date(cursor.year, cursor.month + delta, 1)
    const now = new Date()
    const isCurrent = next.getFullYear() === now.getFullYear() && next.getMonth() === now.getMonth()

    setCursor({ year: next.getFullYear(), month: next.getMonth() })
    setSelected(toDateKey(isCurrent ? now : next))
  }

  return (
    <main className="screen">
      <header className="stack">
        <h1>{t('schedule.title')}</h1>
        <p className="lead">
          {staff
            ? t('schedule.leadStaff')
            : userId === null
              ? t('schedule.leadGuest')
              : t('schedule.leadParent')}
        </p>
      </header>

      {view.error && (
        <p className="alert" role="alert">
          {view.error}
        </p>
      )}

      {!staff && storefront && teacherSlug && <Storefront slug={teacherSlug} />}

      <Calendar
        year={cursor.year}
        month={cursor.month}
        selected={selected}
        marks={marks}
        onSelect={setSelected}
        onMonthChange={changeMonth}
      />

      {(data === undefined || data.kind === 'client') && !staff && (
        <ClientDayPanel
          key={selected}
          day={selected}
          signedIn={userId !== null}
          slots={data?.kind === 'client' ? (data.slots[selected] ?? []) : []}
          bookings={
            data?.kind === 'client'
              ? data.bookings.filter((booking) => dateOf(booking.start) === selected)
              : []
          }
          students={data?.kind === 'client' ? data.students : []}
          readOnly={data?.kind === 'client' && data.childOnly}
          loading={data === undefined}
          onLogin={onLogin}
          onBook={async (start, studentId, note) => {
            await createBooking({ start, student_id: studentId, note: note || undefined })
            view.reload()
          }}
          onStatus={async (id, status) => {
            await setBookingStatus(id, status)
            view.reload()
          }}
        />
      )}

      {staff && (
        <StaffDayPanel
          key={selected}
          day={selected}
          lessons={data?.kind === 'staff' ? data.lessons.filter((lesson) => dateOf(lesson.start) === selected) : []}
          dayOff={data?.kind === 'staff' ? (data.daysOff.find((item) => item.day === selected) ?? null) : null}
          homework={data?.kind === 'staff' ? data.homework : []}
          students={data?.kind === 'staff' ? data.students : []}
          loading={data === undefined}
          onChanged={view.reload}
        />
      )}
    </main>
  )
}
