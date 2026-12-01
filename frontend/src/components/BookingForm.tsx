import { useState, type FormEvent } from 'react'
import { useSubmit } from '../hooks/useSubmit'
import { TextField } from './TextField'
import type { Child, Role } from '../types'

interface BookingFormProps {
  /** Время занятия, например 16:00. */
  time: string
  role: Role
  kids: Child[]
  onBook(childId: number | undefined, note: string): Promise<void>
  onCancel(): void
}

export function BookingForm({ time, role, kids, onBook, onCancel }: BookingFormProps) {
  const { pending, error, run } = useSubmit()
  const [childId, setChildId] = useState(kids.length === 1 ? String(kids[0].id) : '')
  const [note, setNote] = useState('')

  const needsChild = role === 'parent'

  if (needsChild && kids.length === 0) {
    return (
      <div className="card stack">
        <p>Чтобы записаться, сначала добавьте ребёнка на вкладке «Дети».</p>
        <button className="button-quiet" type="button" onClick={onCancel}>
          Закрыть
        </button>
      </div>
    )
  }

  function handleSubmit(event: FormEvent) {
    event.preventDefault()

    void run(() => onBook(needsChild ? Number(childId) : undefined, note.trim()))
  }

  return (
    <form className="card stack" onSubmit={handleSubmit}>
      <h3>Запись на {time}</h3>

      {needsChild && (
        <div className="field">
          <label className="field-label" htmlFor="booking-child">
            Кто занимается
          </label>
          <select
            id="booking-child"
            value={childId}
            onChange={(event) => setChildId(event.target.value)}
            required
          >
            <option value="" disabled>
              Выберите ребёнка
            </option>
            {kids.map((kid) => (
              <option key={kid.id} value={kid.id}>
                {kid.first_name}
              </option>
            ))}
          </select>
        </div>
      )}

      <TextField
        label="Комментарий учителю (необязательно)"
        value={note}
        onChange={setNote}
        maxLength={500}
      />

      <p className="hint">Запись станет действующей, когда учитель её подтвердит.</p>

      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}

      <button className="button" type="submit" disabled={pending}>
        {pending ? 'Записываем…' : 'Записаться'}
      </button>
      <button className="button-quiet" type="button" onClick={onCancel}>
        Выбрать другое время
      </button>
    </form>
  )
}
