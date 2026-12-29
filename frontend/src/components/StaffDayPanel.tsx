import { useState, type FormEvent } from 'react'
import { addDayOff, addLesson, createBooking, moveLesson, patchLesson, removeDayOff, setBookingStatus } from '../api/schedule'
import { formatDay, timeOf, toStartValue } from '../dates'
import { useSubmit } from '../hooks/useSubmit'
import type { BookingStatus, DayOff, HomeworkStaff, Lesson, StudentBrief } from '../types'
import { BookingCard } from './BookingCard'
import { BookingForm } from './BookingForm'
import { LessonHomework } from './LessonHomework'
import { TextField } from './TextField'
import { TimeInput } from './TimeInput'

interface StaffDayPanelProps {
  day: string
  lessons: Lesson[]
  dayOff: DayOff | null
  homework: HomeworkStaff[]
  students: StudentBrief[]
  loading: boolean
  onChanged(): void
}

export function StaffDayPanel({
  day,
  lessons,
  dayOff,
  homework,
  students,
  loading,
  onChanged,
}: StaffDayPanelProps) {
  const dayAction = useSubmit()

  return (
    <section className="card stack" aria-live="polite" aria-busy={loading}>
      <h2>{formatDay(day)}</h2>

      {loading && <p className="hint">Загружаем…</p>}

      {!loading && (
        <>
          <div className="row">
            {dayOff ? (
              <>
                <span className="tag">Выходной</span>
                <button
                  className="button-quiet"
                  type="button"
                  disabled={dayAction.pending}
                  onClick={() =>
                    void dayAction.run(async () => {
                      await removeDayOff(day)
                      onChanged()
                    })
                  }
                >
                  Сделать рабочим
                </button>
              </>
            ) : (
              <button
                className="button-quiet"
                type="button"
                disabled={dayAction.pending}
                onClick={() =>
                  void dayAction.run(async () => {
                    await addDayOff(day)
                    onChanged()
                  })
                }
              >
                Сделать выходным
              </button>
            )}
          </div>

          {dayAction.error && (
            <p className="alert" role="alert">
              {dayAction.error}
            </p>
          )}

          {!dayOff && lessons.length === 0 && (
            <p className="hint">
              На этот день занятий нет. Недельное расписание настраивается на вкладке «Время», а разовое
              занятие можно добавить ниже.
            </p>
          )}

          {!dayOff &&
            lessons.map((lesson) => (
              <LessonCard
                key={lesson.start}
                lesson={lesson}
                homework={homework.filter((item) => item.lesson_start === lesson.start)}
                students={students}
                onChanged={onChanged}
              />
            ))}

          {!dayOff && <AddLessonForm day={day} onChanged={onChanged} />}
        </>
      )}
    </section>
  )
}

function LessonCard({
  lesson,
  homework,
  students,
  onChanged,
}: {
  lesson: Lesson
  homework: HomeworkStaff[]
  students: StudentBrief[]
  onChanged(): void
}) {
  const action = useSubmit()
  const [booking, setBooking] = useState(false)
  const [confirmCancel, setConfirmCancel] = useState(false)
  const [moving, setMoving] = useState(false)
  const [newDay, setNewDay] = useState(lesson.start.slice(0, 10))
  const [newStart, setNewStart] = useState(timeOf(lesson.start))
  const [newEnd, setNewEnd] = useState(timeOf(lesson.end))

  const label = `${timeOf(lesson.start)}–${timeOf(lesson.end)}`
  const taken = lesson.capacity - lesson.seats_left

  async function changeStatus(id: number, status: BookingStatus) {
    await setBookingStatus(id, status)
    onChanged()
  }

  return (
    <article className={`lesson${lesson.cancelled ? ' is-cancelled' : ''}`}>
      <div className="booking-head">
        <strong>
          {label}
          {lesson.title ? `, ${lesson.title}` : ''}
        </strong>
        {lesson.cancelled ? (
          <span className="status status-cancelled">Отменено</span>
        ) : (
          <span className="hint">
            занято {taken} из {lesson.capacity}
          </span>
        )}
      </div>

      {lesson.bookings.map((item) => (
        <BookingCard key={item.id} booking={item} actor="staff" showTime={false} onStatus={changeStatus} />
      ))}

      {action.error && (
        <p className="alert" role="alert">
          {action.error}
        </p>
      )}

      {!lesson.cancelled && (
        <div className="booking-actions">
          <button className="button button-small" type="button" onClick={() => setBooking((value) => !value)}>
            Записать ученика
          </button>
          <button
            className="button-quiet"
            type="button"
            disabled={action.pending || lesson.capacity <= 1}
            aria-label="Уменьшить число мест"
            onClick={() =>
              void action.run(async () => {
                await patchLesson({ start: lesson.start, capacity: lesson.capacity - 1 })
                onChanged()
              })
            }
          >
            Мест −
          </button>
          <button
            className="button-quiet"
            type="button"
            disabled={action.pending || lesson.capacity >= 30}
            aria-label="Увеличить число мест"
            onClick={() =>
              void action.run(async () => {
                await patchLesson({ start: lesson.start, capacity: lesson.capacity + 1 })
                onChanged()
              })
            }
          >
            Мест +
          </button>
          <button className="button-quiet" type="button" onClick={() => setMoving((value) => !value)}>
            Перенести
          </button>
          {confirmCancel ? (
            <button
              className="button-danger"
              type="button"
              disabled={action.pending}
              onClick={() =>
                void action.run(async () => {
                  await patchLesson({ start: lesson.start, cancelled: true })
                  setConfirmCancel(false)
                  onChanged()
                })
              }
            >
              Точно отменить? Записи тоже отменятся
            </button>
          ) : (
            <button className="button-quiet" type="button" onClick={() => setConfirmCancel(true)}>
              Отменить занятие
            </button>
          )}
        </div>
      )}

      {moving && !lesson.cancelled && (
        <form
          className="card stack"
          onSubmit={(event) => {
            event.preventDefault()
            void action.run(async () => {
              await moveLesson({
                start: lesson.start,
                new_start: toStartValue(newDay, newStart),
                new_end: toStartValue(newDay, newEnd),
              })
              setMoving(false)
              onChanged()
            })
          }}
        >
          <h3>Перенести занятие</h3>
          <TextField label="Новая дата" type="date" value={newDay} onChange={setNewDay} required />
          <div className="row">
            <TimeInput label="Начало" value={newStart} onChange={setNewStart} />
            <TimeInput label="Конец" value={newEnd} onChange={setNewEnd} />
          </div>
          <p className="hint">Все записи и домашние задания переедут на новое время.</p>
          <button className="button" type="submit" disabled={action.pending}>
            {action.pending ? 'Переносим…' : 'Перенести'}
          </button>
          <button className="button-quiet" type="button" onClick={() => setMoving(false)}>
            Отмена
          </button>
        </form>
      )}

      {lesson.cancelled && (
        <div className="booking-actions">
          <button
            className="button-quiet"
            type="button"
            disabled={action.pending}
            onClick={() =>
              void action.run(async () => {
                await patchLesson({ start: lesson.start, cancelled: false })
                onChanged()
              })
            }
          >
            Вернуть занятие
          </button>
        </div>
      )}

      {!lesson.cancelled && <LessonHomework lesson={lesson} homework={homework} onChanged={onChanged} />}

      {booking && !lesson.cancelled && (
        <BookingForm
          label={label}
          actor="staff"
          students={students}
          onBook={async (studentId, note) => {
            await createBooking({ start: lesson.start, student_id: studentId, note: note || undefined })
            setBooking(false)
            onChanged()
          }}
          onCancel={() => setBooking(false)}
        />
      )}
    </article>
  )
}

function AddLessonForm({ day, onChanged }: { day: string; onChanged(): void }) {
  const { pending, error, run } = useSubmit()
  const [open, setOpen] = useState(false)
  const [start, setStart] = useState('15:00')
  const [end, setEnd] = useState('15:45')
  const [capacity, setCapacity] = useState('1')
  const [title, setTitle] = useState('')

  if (!open) {
    return (
      <button className="button-quiet" type="button" onClick={() => setOpen(true)}>
        Добавить разовое занятие
      </button>
    )
  }

  function handleSubmit(event: FormEvent) {
    event.preventDefault()

    void run(async () => {
      await addLesson({
        start: toStartValue(day, start),
        end: toStartValue(day, end),
        capacity: Number(capacity),
        title: title.trim() || undefined,
      })
      setOpen(false)
      onChanged()
    })
  }

  return (
    <form className="card stack" onSubmit={handleSubmit}>
      <h3>Разовое занятие</h3>

      <div className="row">
        <TimeInput label="Начало" value={start} onChange={setStart} />
        <TimeInput label="Конец" value={end} onChange={setEnd} />
      </div>
      <TextField
        label="Число мест (1 — индивидуальное)"
        type="number"
        min={1}
        max={30}
        value={capacity}
        onChange={setCapacity}
        required
      />
      <TextField label="Название (необязательно)" value={title} onChange={setTitle} maxLength={100} />

      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}

      <button className="button" type="submit" disabled={pending}>
        {pending ? 'Добавляем…' : 'Добавить'}
      </button>
      <button className="button-quiet" type="button" onClick={() => setOpen(false)}>
        Отмена
      </button>
    </form>
  )
}
