import { useState } from 'react'
import { BookingCard } from './BookingCard'
import { BookingForm } from './BookingForm'
import { formatDay, toStartValue } from '../dates'
import type { Booking, BookingStatus, Child, Role } from '../types'

interface DayPanelProps {
  day: string
  /** null: гость без входа. */
  role: Role | null
  free: string[]
  bookings: Booking[]
  kids: Child[]
  loading: boolean
  onLogin?: () => void
  onBook(start: string, childId: number | undefined, note: string): Promise<void>
  onStatus(id: number, status: BookingStatus): Promise<void>
}

export function DayPanel({
  day,
  role,
  free,
  bookings,
  kids,
  loading,
  onLogin,
  onBook,
  onStatus,
}: DayPanelProps) {
  const [picked, setPicked] = useState<string | null>(null)

  const isTeacher = role === 'teacher'
  // Записываться могут родитель (за ребёнка) и ученик (за себя).
  const clientRole = role === 'parent' || role === 'student' ? role : null

  return (
    <section className="card stack" aria-live="polite" aria-busy={loading}>
      <h2>{formatDay(day)}</h2>

      {loading && <p className="hint">Загружаем…</p>}

      {!loading && bookings.length > 0 && (
        <div className="stack">
          <h3>{isTeacher ? 'Записи' : 'Ваши записи'}</h3>
          {bookings.map((booking) => (
            <BookingCard
              key={booking.id}
              booking={booking}
              actor={isTeacher ? 'teacher' : 'client'}
              onStatus={onStatus}
            />
          ))}
        </div>
      )}

      {!loading && (
        <div className="stack">
          <h3>Свободное время</h3>

          {free.length === 0 && (
            <p className="hint">
              {isTeacher && bookings.length === 0
                ? 'На этот день записей нет. Часы приёма настраиваются на вкладке «Часы».'
                : 'На этот день свободного времени нет.'}
            </p>
          )}

          {free.length > 0 && (
            <div className="slots">
              {free.map((time) => (
                <button
                  key={time}
                  type="button"
                  className={`slot${picked === time ? ' is-picked' : ''}`}
                  // Учитель видит время для справки, записывать себя ему не нужно.
                  disabled={isTeacher}
                  onClick={() => (clientRole ? setPicked(time) : onLogin?.())}
                >
                  {time}
                </button>
              ))}
            </div>
          )}

          {role === null && free.length > 0 && (
            <p className="hint">Чтобы записаться, войдите в аккаунт.</p>
          )}
        </div>
      )}

      {clientRole && picked && free.includes(picked) && (
        <BookingForm
          key={picked}
          time={picked}
          role={clientRole}
          kids={kids}
          onBook={async (childId, note) => {
            await onBook(toStartValue(day, picked), childId, note)
            setPicked(null)
          }}
          onCancel={() => setPicked(null)}
        />
      )}
    </section>
  )
}
