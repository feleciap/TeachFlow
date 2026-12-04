import { useState } from 'react'
import { formatDay, timeOf } from '../dates'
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
}: ClientDayPanelProps) {
  const [picked, setPicked] = useState<string | null>(null)

  const pickedSlot = slots.find((slot) => slot.start === picked)

  return (
    <section className="card stack" aria-live="polite" aria-busy={loading}>
      <h2>{formatDay(day)}</h2>

      {loading && <p className="hint">Загружаем…</p>}

      {!loading && bookings.length > 0 && (
        <div className="stack">
          <h3>Ваши записи</h3>
          {bookings.map((booking) => (
            <BookingCard key={booking.id} booking={booking} actor="parent" onStatus={onStatus} />
          ))}
        </div>
      )}

      {!loading && (
        <div className="stack">
          <h3>Свободное время</h3>

          {slots.length === 0 && <p className="hint">На этот день свободных мест нет.</p>}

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
                  {slot.capacity > 1 && <small>мест: {slot.seats_left}</small>}
                </button>
              ))}
            </div>
          )}

          {!signedIn && slots.length > 0 && <p className="hint">Чтобы записаться, войдите в аккаунт.</p>}
        </div>
      )}

      {signedIn && pickedSlot && (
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
