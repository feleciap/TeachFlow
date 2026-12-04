import { useState, type FormEvent } from 'react'
import { useSubmit } from '../hooks/useSubmit'
import { studentName } from '../roles'
import type { StudentBrief } from '../types'
import { TextField } from './TextField'

interface BookingFormProps {
  /** Например, «16:00–17:00». */
  label: string
  actor: 'staff' | 'parent'
  students: StudentBrief[]
  onBook(studentId: number, note: string): Promise<void>
  onCancel(): void
}

export function BookingForm({ label, actor, students, onBook, onCancel }: BookingFormProps) {
  const { pending, error, run } = useSubmit()
  const [studentId, setStudentId] = useState(students.length === 1 ? String(students[0].id) : '')
  const [note, setNote] = useState('')

  if (students.length === 0) {
    return (
      <div className="card stack">
        <p>
          {actor === 'parent'
            ? 'Чтобы записаться, сначала привяжите ребёнка на вкладке «Дети»: напишите запрос учителю.'
            : 'Сначала добавьте ученика на вкладке «Ученики».'}
        </p>
        <button className="button-quiet" type="button" onClick={onCancel}>
          Закрыть
        </button>
      </div>
    )
  }

  function handleSubmit(event: FormEvent) {
    event.preventDefault()

    void run(() => onBook(Number(studentId), note.trim()))
  }

  return (
    <form className="card stack" onSubmit={handleSubmit}>
      <h3>Запись на {label}</h3>

      <div className="field">
        <label className="field-label" htmlFor="booking-student">
          Кто занимается
        </label>
        <select
          id="booking-student"
          value={studentId}
          onChange={(event) => setStudentId(event.target.value)}
          required
        >
          <option value="" disabled>
            Выберите ученика
          </option>
          {students.map((student) => (
            <option key={student.id} value={student.id}>
              {studentName(student)}
            </option>
          ))}
        </select>
      </div>

      <TextField
        label="Комментарий (необязательно)"
        value={note}
        onChange={setNote}
        maxLength={500}
      />

      {actor === 'parent' && (
        <p className="hint">Запись станет действующей, когда учитель её подтвердит.</p>
      )}

      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}

      <button className="button" type="submit" disabled={pending}>
        {pending ? 'Записываем…' : 'Записать'}
      </button>
      <button className="button-quiet" type="button" onClick={onCancel}>
        Отмена
      </button>
    </form>
  )
}
