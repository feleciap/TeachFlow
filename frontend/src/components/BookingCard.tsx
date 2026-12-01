import { useSubmit } from '../hooks/useSubmit'
import { timeOf } from '../dates'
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

function actionsFor(actor: 'teacher' | 'client', status: BookingStatus): Action[] {
  if (actor === 'teacher') {
    if (status === 'pending') {
      return [
        { label: 'Подтвердить', status: 'confirmed', primary: true },
        { label: 'Отклонить', status: 'declined' },
      ]
    }

    if (status === 'confirmed') {
      return [
        { label: 'Занятие прошло', status: 'completed', primary: true },
        { label: 'Отменить', status: 'cancelled' },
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
  actor: 'teacher' | 'client'
  onStatus(id: number, status: BookingStatus): Promise<void>
}

export function BookingCard({ booking, actor, onStatus }: BookingCardProps) {
  const { pending, error, run } = useSubmit()
  const actions = actionsFor(actor, booking.status)

  // У записи на ребёнка показываем имя ребёнка, у взрослого клиента его самого.
  const who = booking.child_name
    ? `${booking.child_name} (${booking.client_name})`
    : booking.client_name

  return (
    <article className="booking">
      <div className="booking-head">
        <strong>
          {timeOf(booking.start)}–{timeOf(booking.end)}
        </strong>
        <span className={`status status-${booking.status}`}>{STATUS_LABELS[booking.status]}</span>
      </div>

      {actor === 'teacher' && (
        <p>
          {who}
          {booking.client_contact && <span className="hint"> · {booking.client_contact}</span>}
        </p>
      )}
      {actor === 'client' && booking.child_name && <p>{booking.child_name}</p>}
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
