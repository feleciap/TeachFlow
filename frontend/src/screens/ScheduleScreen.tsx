import { useEffect, useState } from 'react'
import { listChildren } from '../api/children'
import { errorMessage } from '../api/client'
import { createBooking, getAvailability, getBookings, setBookingStatus } from '../api/schedule'
import { useAuth } from '../auth/useAuth'
import { Calendar, type DayMark } from '../components/Calendar'
import { DayPanel } from '../components/DayPanel'
import { dateOf, monthRange, toDateKey } from '../dates'
import type { Booking, BookingStatus, Child } from '../types'

interface LoadedData {
  key: string
  free: Record<string, string[]>
  bookings: Booking[]
  kids: Child[]
  error: string | null
}

// Эти статусы на календаре не отмечаем: время снова свободно.
const HIDDEN_ON_CALENDAR: BookingStatus[] = ['declined', 'cancelled']

export function ScheduleScreen({ onLogin }: { onLogin?: () => void }) {
  const { user } = useAuth()
  const userId = user?.id ?? null
  const role = user?.role ?? null

  const [cursor, setCursor] = useState(() => {
    const now = new Date()

    return { year: now.getFullYear(), month: now.getMonth() }
  })
  const [selected, setSelected] = useState(() => toDateKey(new Date()))
  const [reloadTick, setReloadTick] = useState(0)
  const [data, setData] = useState<LoadedData | null>(null)

  const { from, to } = monthRange(cursor.year, cursor.month)
  const key = `${from}|${to}|${userId ?? 'guest'}|${reloadTick}`

  useEffect(() => {
    let cancelled = false

    const bookingsRequest = userId === null ? Promise.resolve<Booking[]>([]) : getBookings(from, to)
    const kidsRequest = role === 'parent' ? listChildren() : Promise.resolve<Child[]>([])

    Promise.all([getAvailability(from, to), bookingsRequest, kidsRequest])
      .then(([availability, bookings, kids]) => {
        if (cancelled) return

        setData({
          key,
          free: Object.fromEntries(availability.days.map((day) => [day.date, day.slots])),
          bookings,
          kids,
          error: null,
        })
      })
      .catch((error: unknown) => {
        if (cancelled) return

        setData({ key, free: {}, bookings: [], kids: [], error: errorMessage(error) })
      })

    return () => {
      cancelled = true
    }
  }, [key, from, to, userId, role])

  const loaded = data?.key === key ? data : null

  const marks: Record<string, DayMark | undefined> = {}

  if (loaded) {
    for (const [day, slots] of Object.entries(loaded.free)) {
      marks[day] = { free: slots.length > 0, bookings: 0 }
    }

    for (const booking of loaded.bookings) {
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

  function reload() {
    setReloadTick((tick) => tick + 1)
  }

  const dayBookings = (loaded?.bookings ?? []).filter(
    (booking) => dateOf(booking.start) === selected,
  )

  return (
    <main className="screen">
      <header className="stack">
        <div className="screen-top">
          <span className="brand">TeachFlow</span>
          {onLogin && (
            <button className="button-quiet" type="button" onClick={onLogin}>
              Войти
            </button>
          )}
        </div>
        <h1>Расписание</h1>
        <p className="lead">
          {role === 'teacher'
            ? 'Выберите день, чтобы увидеть все записи.'
            : role === null
              ? 'Посмотрите, когда у учителя есть свободное время.'
              : 'Выберите день и время, чтобы записаться на занятие.'}
        </p>
      </header>

      {loaded?.error && (
        <p className="alert" role="alert">
          {loaded.error}
        </p>
      )}

      <Calendar
        year={cursor.year}
        month={cursor.month}
        selected={selected}
        marks={marks}
        onSelect={setSelected}
        onMonthChange={changeMonth}
      />

      <DayPanel
        key={selected}
        day={selected}
        role={role}
        free={loaded?.free[selected] ?? []}
        bookings={dayBookings}
        kids={loaded?.kids ?? []}
        loading={loaded === null}
        onLogin={onLogin}
        onBook={async (start, childId, note) => {
          await createBooking({ start, child_id: childId, note: note || undefined })
          reload()
        }}
        onStatus={async (id, status) => {
          await setBookingStatus(id, status)
          reload()
        }}
      />
    </main>
  )
}
