import { useState, type FormEvent } from 'react'
import { createHomework, deleteHomework } from '../api/learning'
import { formatShortDay } from '../dates'
import { useSubmit } from '../hooks/useSubmit'
import { studentName } from '../roles'
import type { HomeworkStaff, Lesson } from '../types'
import { PhotoGallery } from './PhotoGallery'
import { PhotoPicker } from './PhotoPicker'
import { TextArea } from './TextArea'
import { TextField } from './TextField'

const WHOLE_LESSON = 'all'

/** Задания к одному занятию: список с отметками «сделано» и форма нового задания. */
export function LessonHomework({
  lesson,
  homework,
  onChanged,
}: {
  lesson: Lesson
  homework: HomeworkStaff[]
  onChanged(): void
}) {
  const [open, setOpen] = useState(false)

  // Ученики занятия: только те, у кого запись ещё действует.
  const students = lesson.bookings
    .filter((booking) => booking.status !== 'declined' && booking.status !== 'cancelled')
    .map((booking) => booking.student)
    .filter((student, index, all) => all.findIndex((other) => other.id === student.id) === index)

  return (
    <div className="stack">
      {homework.map((item) => (
        <HomeworkItem key={item.id} item={item} onChanged={onChanged} />
      ))}

      {!open && students.length > 0 && (
        <button className="button-quiet" type="button" onClick={() => setOpen(true)}>
          Задать домашнее задание
        </button>
      )}

      {!open && students.length === 0 && homework.length === 0 && (
        <p className="hint">Домашнее задание можно задать, когда на занятие кто-то записан.</p>
      )}

      {open && (
        <HomeworkForm
          lesson={lesson}
          students={students}
          onDone={() => {
            setOpen(false)
            onChanged()
          }}
          onCancel={() => setOpen(false)}
        />
      )}
    </div>
  )
}

function HomeworkItem({ item, onChanged }: { item: HomeworkStaff; onChanged(): void }) {
  const { pending, error, run } = useSubmit()
  const [confirm, setConfirm] = useState(false)

  const doneCount = item.recipients.filter((recipient) => recipient.done).length

  return (
    <article className="homework">
      <div className="booking-head">
        <strong>Домашнее задание</strong>
        <span className="hint">
          {item.student ? studentName(item.student) : 'Всем на занятии'}
        </span>
      </div>

      <p>{item.text}</p>

      <PhotoGallery photos={item.photos} />

      {item.due_date && <span className="hint">Сдать до {formatShortDay(item.due_date)}</span>}

      <span className="hint">
        Сделано: {doneCount} из {item.recipients.length}
      </span>

      {item.recipients.map((recipient) => (
        <span key={recipient.student.id} className={recipient.done ? 'done-mark' : 'hint'}>
          {recipient.done ? '✓' : '○'} {studentName(recipient.student)}
        </span>
      ))}

      {item.recipients.map((recipient) => (
        <PhotoGallery key={`a-${recipient.student.id}`} photos={recipient.answer_photos} />
      ))}

      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}

      <div className="booking-actions">
        {confirm ? (
          <button
            className="button-danger"
            type="button"
            disabled={pending}
            onClick={() =>
              void run(async () => {
                await deleteHomework(item.id)
                onChanged()
              })
            }
          >
            Точно удалить
          </button>
        ) : (
          <button className="button-quiet" type="button" onClick={() => setConfirm(true)}>
            Удалить задание
          </button>
        )}
      </div>
    </article>
  )
}

function HomeworkForm({
  lesson,
  students,
  onDone,
  onCancel,
}: {
  lesson: Lesson
  students: { id: number; first_name: string; last_name: string | null }[]
  onDone(): void
  onCancel(): void
}) {
  const { pending, error, run } = useSubmit()
  const [text, setText] = useState('')
  const [dueDate, setDueDate] = useState('')
  const [target, setTarget] = useState(WHOLE_LESSON)
  const [photos, setPhotos] = useState<string[]>([])

  function handleSubmit(event: FormEvent) {
    event.preventDefault()

    void run(async () => {
      await createHomework({
        start: lesson.start,
        student_id: target === WHOLE_LESSON ? null : Number(target),
        text: text.trim(),
        due_date: dueDate || undefined,
        photos,
      })
      onDone()
    })
  }

  return (
    <form className="card stack" onSubmit={handleSubmit}>
      <h3>Новое задание</h3>

      <TextArea label="Что задать" value={text} onChange={setText} maxLength={2000} required />

      <div className="field">
        <label className="field-label" htmlFor="hw-target">
          Кому
        </label>
        <select id="hw-target" value={target} onChange={(event) => setTarget(event.target.value)}>
          <option value={WHOLE_LESSON}>Всем, кто записан на занятие</option>
          {students.map((student) => (
            <option key={student.id} value={student.id}>
              {studentName(student)}
            </option>
          ))}
        </select>
      </div>

      <TextField label="Сдать до (необязательно)" type="date" value={dueDate} onChange={setDueDate} />
      <PhotoPicker photos={photos} onChange={setPhotos} />

      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}

      <button className="button" type="submit" disabled={pending || text.trim() === ''}>
        {pending ? 'Сохраняем…' : 'Задать'}
      </button>
      <button className="button-quiet" type="button" onClick={onCancel}>
        Отмена
      </button>
    </form>
  )
}
