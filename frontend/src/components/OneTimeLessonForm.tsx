import { useState, type FormEvent } from 'react'
import { addLesson } from '../api/schedule'
import { formatShortDay, toDateKey, toStartValue } from '../dates'
import { useSubmit } from '../hooks/useSubmit'
import { TextField } from './TextField'

/** Разовое занятие в конкретный день: в недельное расписание оно не попадает и не повторяется. */
export function OneTimeLessonForm() {
  const { pending, error, run } = useSubmit()
  const [day, setDay] = useState(toDateKey(new Date()))
  const [start, setStart] = useState('15:00')
  const [end, setEnd] = useState('15:45')
  const [capacity, setCapacity] = useState('1')
  const [title, setTitle] = useState('')
  const [added, setAdded] = useState<string | null>(null)

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setAdded(null)

    void run(async () => {
      await addLesson({
        start: toStartValue(day, start),
        end: toStartValue(day, end),
        capacity: Number(capacity),
        title: title.trim() || undefined,
      })
      setAdded(`${formatShortDay(day)}, ${start}–${end}`)
    })
  }

  return (
    <form className="card stack" onSubmit={handleSubmit}>
      <h2>Разовое занятие</h2>
      <p className="hint">
        Одно занятие в выбранный день. Оно не повторяется на следующих неделях. Ученика можно записать на
        него в календаре или на странице ученика.
      </p>

      <TextField label="Дата" type="date" value={day} onChange={setDay} required />
      <div className="row">
        <TextField label="Начало" type="time" value={start} onChange={setStart} required />
        <TextField label="Конец" type="time" value={end} onChange={setEnd} required />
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
      {added && <p className="done-mark">✓ Добавлено: {added}</p>}

      <button className="button" type="submit" disabled={pending || day === ''}>
        {pending ? 'Добавляем…' : 'Добавить занятие'}
      </button>
    </form>
  )
}
