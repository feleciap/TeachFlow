import { timeOf } from '../dates'
import { useSubmit } from '../hooks/useSubmit'
import { studentName } from '../roles'
import type { Booking, BookingStatus } from '../types'

const STATUS_LABELS: Record<BookingStatus, string> = {
  pending: 'Ждёт подтверждения',
  confirmed: 'Подтверждено',
  declined: 'Отклонено',
  cancelled: 'Отменено',
  completed: 'Проведено',
}

interface Action {
  label: string
  status: BookingStatus
  primary?: boolean
}

type Actor = 'staff' | 'parent'

function actionsFor(actor: Actor, status: BookingStatus): Action[] {
  if (actor === 'staff') {
    if (status === 'pending') {
      return [
        { label: 'Подтвердить', status: 'confirmed', primary: true },
        { label: 'Отклонить', status: 'declined' },
      ]
    }

    if (status === 'confirmed') {
      return [
        { label: 'Занятие прошло', status: 'completed', primary: true },
        { label: 'Отменить запись', status: 'cancelled' },
      ]
    }

    return []
  }

  return status === 'pending' || status === 'confirmed'
    ? [{ label: 'Отменить запись', status: 'cancelled' }]
    : []
}

interface BookingCardProps {
  booking: Booking
  actor: Actor
  /** Показывать время (в списке занятия оно уже в заголовке). */
  showTime?: boolean
  onStatus(id: number, status: BookingStatus): Promise<void>
}

export function BookingCard({ booking, actor, showTime = true, onStatus }: BookingCardProps) {
  const { pending, error, run } = useSubmit()
  const actions = actionsFor(actor, booking.status)

  return (
    <article className="booking">
      <div className="booking-head">
        <strong>
          {showTime
            ? `${timeOf(booking.start)}–${timeOf(booking.end)}, ${studentName(booking.student)}`
            : studentName(booking.student)}
        </strong>
        <span className={`status status-${booking.status}`}>{STATUS_LABELS[booking.status]}</span>
      </div>

      {actor === 'staff' && booking.booked_by && (
        <p className="hint">Записал: {booking.booked_by}</p>
      )}
      {booking.note && <p className="hint">{booking.note}</p>}

      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}

      {actions.length > 0 && (
        <div className="booking-actions">
          {actions.map((action) => (
            <button
              key={action.status}
              className={action.primary ? 'button button-small' : 'button-quiet'}
              type="button"
              disabled={pending}
              onClick={() => void run(() => onStatus(booking.id, action.status))}
            >
              {action.label}
            </button>
          ))}
        </div>
      )}
    </article>
  )
}
