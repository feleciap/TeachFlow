import { useState } from 'react'
import { formatDay, timeOf } from '../dates'
import { useI18n } from '../i18n/useI18n'
import type { Booking, BookingStatus, PublicSlot, StudentBrief } from '../types'
import { BookingCard } from './BookingCard'
import { BookingForm } from './BookingForm'

interface ClientDayPanelProps {
  day: string
  /** false: гость без входа. */
  signedIn: boolean
  slots: PublicSlot[]
  bookings: Booking[]
  students: StudentBrief[]
  loading: boolean
  onLogin?: () => void
  onBook(start: string, studentId: number, note: string): Promise<void>
  onStatus(id: number, status: BookingStatus): Promise<void>
  /** Ребёнок: видит свои занятия, но не записывается и не отменяет. */
  readOnly?: boolean
}

function slotLabel(slot: PublicSlot): string {
  return `${timeOf(slot.start)}–${timeOf(slot.end)}`
}

/** День глазами родителя или гостя: свои записи и свободные места. */
export function ClientDayPanel({
  day,
  signedIn,
  slots,
  bookings,
  students,
  loading,
  onLogin,
  onBook,
  onStatus,
  readOnly = false,
}: ClientDayPanelProps) {
  const { t } = useI18n()
  const [picked, setPicked] = useState<string | null>(null)

  const pickedSlot = slots.find((slot) => slot.start === picked)

  return (
    <section className="card stack" aria-live="polite" aria-busy={loading}>
      <h2>{formatDay(day)}</h2>

      {loading && <p className="hint">{t('common.loading')}</p>}

      {!loading && bookings.length > 0 && (
        <div className="stack">
          <h3>{t('day.yourBookings')}</h3>
          {bookings.map((booking) => (
            <BookingCard key={booking.id} booking={booking} actor={readOnly ? 'viewer' : 'parent'} onStatus={onStatus} />
          ))}
        </div>
      )}

      {!loading && !readOnly && (
        <div className="stack">
          <h3>{t('day.freeTime')}</h3>

          {slots.length === 0 && <p className="hint">{t('day.noFree')}</p>}

          {slots.length > 0 && (
            <div className="slots">
              {slots.map((slot) => (
                <button
                  key={slot.start}
                  type="button"
                  className={`slot${picked === slot.start ? ' is-picked' : ''}`}
                  onClick={() => (signedIn ? setPicked(slot.start) : onLogin?.())}
                >
                  <span>{slotLabel(slot)}</span>
                  {slot.title && <small>{slot.title}</small>}
                  {slot.capacity > 1 && <small>{t('day.seats', { n: slot.seats_left })}</small>}
                </button>
              ))}
            </div>
          )}

          {!signedIn && slots.length > 0 && <p className="hint">{t('day.signInToBook')}</p>}
        </div>
      )}

      {signedIn && !readOnly && pickedSlot && (
        <BookingForm
          key={pickedSlot.start}
          label={slotLabel(pickedSlot)}
          actor="parent"
          students={students}
          onBook={async (studentId, note) => {
            await onBook(pickedSlot.start, studentId, note)
            setPicked(null)
          }}
          onCancel={() => setPicked(null)}
        />
      )}
    </section>
  )
}
