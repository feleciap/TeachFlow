import { useEffect, useState } from 'react'
import { errorMessage } from '../api/client'
import { getWorkingHours, saveWorkingHours } from '../api/schedule'
import { WEEKDAYS_FULL } from '../dates'
import { useSubmit } from '../hooks/useSubmit'
import type { WorkingHoursItem } from '../types'

export function WorkingHoursScreen() {
  const [items, setItems] = useState<WorkingHoursItem[] | null>(null)
  const [lessonMinutes, setLessonMinutes] = useState<number | null>(null)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [saved, setSaved] = useState(false)

  const { pending, error, run } = useSubmit()

  useEffect(() => {
    let cancelled = false

    getWorkingHours()
      .then((result) => {
        if (cancelled) return

        setItems(result.items)
        setLessonMinutes(result.lesson_minutes)
      })
      .catch((caught: unknown) => {
        if (!cancelled) setLoadError(errorMessage(caught))
      })

    return () => {
      cancelled = true
    }
  }, [])

  function update(index: number, field: 'start' | 'end', value: string) {
    setSaved(false)
    setItems((current) =>
      (current ?? []).map((item, i) => (i === index ? { ...item, [field]: value } : item)),
    )
  }

  function addWindow(weekday: number) {
    setSaved(false)
    setItems((current) => [...(current ?? []), { weekday, start: '15:00', end: '19:00' }])
  }

  function removeWindow(index: number) {
    setSaved(false)
    setItems((current) => (current ?? []).filter((_, i) => i !== index))
  }

  function handleSave() {
    void run(async () => {
      const result = await saveWorkingHours(items ?? [])

      setItems(result.items)
      setSaved(true)
    })
  }

  return (
    <main className="screen">
      <header className="stack">
        <span className="brand">TeachFlow</span>
        <h1>Часы приёма</h1>
        <p className="lead">
          В эти часы клиенты видят свободное время и могут записаться.
          {lessonMinutes && ` Длительность занятия: ${lessonMinutes} минут.`}
        </p>
      </header>

      {loadError && (
        <p className="alert" role="alert">
          {loadError}
        </p>
      )}

      {items === null && !loadError && <p className="hint">Загружаем…</p>}

      {items && (
        <>
          <section className="card stack">
            {WEEKDAYS_FULL.map((name, weekday) => (
              <div className="hours-day" key={name}>
                <div className="hours-day-head">
                  <h2>{name}</h2>
                  <button className="button-quiet" type="button" onClick={() => addWindow(weekday)}>
                    Добавить окно
                  </button>
                </div>

                {items.every((item) => item.weekday !== weekday) && (
                  <p className="hint">Выходной</p>
                )}

                {items.map((item, index) =>
                  item.weekday === weekday ? (
                    <div className="hours-row" key={index}>
                      <label className="visually-hidden" htmlFor={`start-${index}`}>
                        {name}: начало
                      </label>
                      <input
                        id={`start-${index}`}
                        type="time"
                        value={item.start}
                        onChange={(event) => update(index, 'start', event.target.value)}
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
                        onChange={(event) => update(index, 'end', event.target.value)}
                        required
                      />
                      <button
                        className="button-quiet"
                        type="button"
                        onClick={() => removeWindow(index)}
                        aria-label={`Удалить окно ${item.start}–${item.end}, ${name}`}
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
          {saved && <p className="hint">Часы приёма сохранены.</p>}

          <button className="button" type="button" disabled={pending} onClick={handleSave}>
            {pending ? 'Сохраняем…' : 'Сохранить'}
          </button>
        </>
      )}
    </main>
  )
}
