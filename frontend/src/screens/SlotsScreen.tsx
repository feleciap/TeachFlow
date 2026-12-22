import { useState } from 'react'
import { getSlots, saveSlots } from '../api/schedule'
import { weekdaysFull } from '../dates'
import { useLoad } from '../hooks/useLoad'
import { useSubmit } from '../hooks/useSubmit'
import { OneTimeLessonForm } from '../components/OneTimeLessonForm'
import type { SlotTemplate } from '../types'

/** Недельное расписание: любое время начала и конца, любое число мест. */
export function SlotsScreen() {
  const loaded = useLoad(getSlots, 'slots')
  // null: пока человек ничего не менял, показываем то, что пришло с сервера.
  const [edited, setEdited] = useState<SlotTemplate[] | null>(null)
  const [saved, setSaved] = useState(false)
  const { pending, error, run } = useSubmit()

  const items = edited ?? loaded.data ?? null

  function change(next: SlotTemplate[]) {
    setSaved(false)
    setEdited(next)
  }

  function update(index: number, patch: Partial<SlotTemplate>) {
    change((items ?? []).map((item, i) => (i === index ? { ...item, ...patch } : item)))
  }

  function handleSave() {
    void run(async () => {
      const result = await saveSlots(items ?? [])

      setEdited(result)
      setSaved(true)
    })
  }

  return (
    <main className="screen">
      <header className="stack">
        <span className="brand">TeachFlow</span>
        <h1>Время занятий</h1>
        <p className="lead">
          Ниже два способа: занятия, которые повторяются каждую неделю, и разовое занятие в один день.
          Выходные дни отмечаются в календаре.
        </p>
        <OneTimeLessonForm />
        <h2>Каждую неделю</h2>
        <p className="hint">
          Время начала и конца любое, например 14:15–15:00. Число мест 1 — индивидуальное занятие, больше —
          группа. Чтобы закрепить такое время за конкретным учеником, откройте его страницу.
        </p>
      </header>

      {loaded.error && (
        <p className="alert" role="alert">
          {loaded.error}
        </p>
      )}

      {items === null && !loaded.error && <p className="hint">Загружаем…</p>}

      {items && (
        <>
          <section className="card stack">
            {weekdaysFull().map((name, weekday) => (
              <div className="hours-day" key={name}>
                <div className="hours-day-head">
                  <h2>{name}</h2>
                  <button
                    className="button-quiet"
                    type="button"
                    onClick={() =>
                      change([
                        ...items,
                        { weekday, start: '15:00', end: '15:45', capacity: 1, title: null },
                      ])
                    }
                  >
                    Добавить
                  </button>
                </div>

                {items.every((item) => item.weekday !== weekday) && <p className="hint">Занятий нет</p>}

                {items.map((item, index) =>
                  item.weekday === weekday ? (
                    <div className="slot-row" key={index}>
                      <label className="visually-hidden" htmlFor={`start-${index}`}>
                        {name}: начало
                      </label>
                      <input
                        id={`start-${index}`}
                        type="time"
                        value={item.start}
                        onChange={(event) => update(index, { start: event.target.value })}
                        required
                      />
                      <span aria-hidden="true">–</span>
                      <label className="visually-hidden" htmlFor={`end-${index}`}>
                        {name}: конец
                      </label>
                      <input
                        id={`end-${index}`}
                        type="time"
                        value={item.end}
                        onChange={(event) => update(index, { end: event.target.value })}
                        required
                      />
                      <label className="visually-hidden" htmlFor={`cap-${index}`}>
                        {name}: число мест
                      </label>
                      <input
                        id={`cap-${index}`}
                        className="input-narrow"
                        type="number"
                        min={1}
                        max={30}
                        value={item.capacity}
                        title="Число мест"
                        onChange={(event) => update(index, { capacity: Number(event.target.value) || 1 })}
                        required
                      />
                      <label className="visually-hidden" htmlFor={`title-${index}`}>
                        {name}: название
                      </label>
                      <input
                        id={`title-${index}`}
                        className="input-title"
                        placeholder="Название (необязательно)"
                        value={item.title ?? ''}
                        maxLength={100}
                        onChange={(event) => update(index, { title: event.target.value || null })}
                      />
                      <button
                        className="button-quiet"
                        type="button"
                        onClick={() => change(items.filter((_, i) => i !== index))}
                        aria-label={`Удалить занятие ${item.start}–${item.end}, ${name}`}
                      >
                        Удалить
                      </button>
                    </div>
                  ) : null,
                )}
              </div>
            ))}
          </section>

          {error && (
            <p className="alert" role="alert">
              {error}
            </p>
          )}
          {saved && (
            <p className="hint">Сохранено. Уже сделанные записи не меняются, новое расписание действует для остальных занятий.</p>
          )}

          <button className="button" type="button" disabled={pending} onClick={handleSave}>
            {pending ? 'Сохраняем…' : 'Сохранить'}
          </button>
        </>
      )}
    </main>
  )
}
