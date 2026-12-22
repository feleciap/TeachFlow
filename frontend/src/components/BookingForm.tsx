import { useState, type FormEvent } from 'react'
import { useSubmit } from '../hooks/useSubmit'
import { useI18n } from '../i18n/useI18n'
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
  const { t } = useI18n()
  const { pending, error, run } = useSubmit()
  const [studentId, setStudentId] = useState(students.length === 1 ? String(students[0].id) : '')
  const [note, setNote] = useState('')

  if (students.length === 0) {
    return (
      <div className="card stack">
        <p>
          {actor === 'parent' ? t('booking.noStudentsParent') : t('booking.noStudentsStaff')}
        </p>
        <button className="button-quiet" type="button" onClick={onCancel}>
          {t('common.close')}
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
      <h3>{t('booking.title', { label })}</h3>

      <div className="field">
        <label className="field-label" htmlFor="booking-student">
          {t('booking.who')}
        </label>
        <select
          id="booking-student"
          value={studentId}
          onChange={(event) => setStudentId(event.target.value)}
          required
        >
          <option value="" disabled>
            {t('booking.pick')}
          </option>
          {students.map((student) => (
            <option key={student.id} value={student.id}>
              {studentName(student)}
            </option>
          ))}
        </select>
      </div>

      <TextField
        label={t('booking.note')}
        value={note}
        onChange={setNote}
        maxLength={500}
      />

      {actor === 'parent' && (
        <p className="hint">{t('booking.confirmHint')}</p>
      )}

      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}

      <button className="button" type="submit" disabled={pending}>
        {pending ? t('booking.submitting') : t('booking.submit')}
      </button>
      <button className="button-quiet" type="button" onClick={onCancel}>
        {t('common.cancel')}
      </button>
    </form>
  )
}
