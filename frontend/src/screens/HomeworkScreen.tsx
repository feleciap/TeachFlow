import { getMyHomework, setHomeworkDone } from '../api/learning'
import { addDays, formatShortDay, timeOf, toDateKey } from '../dates'
import { useLoad } from '../hooks/useLoad'
import { useSubmit } from '../hooks/useSubmit'
import { studentName } from '../roles'
import type { HomeworkParent } from '../types'

/** Родитель: домашние задания детей за последний месяц и на месяц вперёд. */
export function HomeworkScreen() {
  const today = toDateKey(new Date())
  const homework = useLoad(() => getMyHomework(addDays(today, -30), addDays(today, 30)), today)
  const { pending, error, run } = useSubmit()

  const items = homework.data ?? []
  const open = items.filter((item) => !item.done)
  const finished = items.filter((item) => item.done)

  // Имя ребёнка показываем, только если детей несколько.
  const manyChildren = new Set(items.map((item) => item.student.id)).size > 1

  function toggle(item: HomeworkParent) {
    void run(async () => {
      await setHomeworkDone(item.id, item.student.id, !item.done)
      homework.reload()
    })
  }

  function renderItem(item: HomeworkParent) {
    return (
      <article className={`homework${item.done ? ' is-done' : ''}`} key={`${item.id}-${item.student.id}`}>
        <div className="booking-head">
          <strong>
            {formatShortDay(item.lesson_start.slice(0, 10))}, {timeOf(item.lesson_start)}
            {item.lesson_title ? `, ${item.lesson_title}` : ''}
          </strong>
          {item.done && <span className="done-mark">Сделано</span>}
        </div>

        {manyChildren && <span className="hint">{studentName(item.student)}</span>}

        <p>{item.text}</p>

        {item.due_date && <span className="hint">Сдать до {formatShortDay(item.due_date)}</span>}

        <div className="booking-actions">
          <button
            className={item.done ? 'button-quiet' : 'button button-small'}
            type="button"
            disabled={pending}
            onClick={() => toggle(item)}
          >
            {item.done ? 'Вернуть в работу' : 'Отметить «сделано»'}
          </button>
        </div>
      </article>
    )
  }

  return (
    <main className="screen">
      <header className="stack">
        <span className="brand">TeachFlow</span>
        <h1>Задания</h1>
        <p className="lead">Домашние задания, которые учитель выдал после занятий.</p>
      </header>

      {(homework.error || error) && (
        <p className="alert" role="alert">
          {homework.error ?? error}
        </p>
      )}

      {homework.loading && <p className="hint">Загружаем…</p>}

      {!homework.loading && items.length === 0 && (
        <section className="card">
          <p className="hint">Заданий пока нет. Когда учитель выдаст задание, оно появится здесь.</p>
        </section>
      )}

      {open.length > 0 && (
        <section className="stack">
          <h2>Нужно сделать ({open.length})</h2>
          {open.map(renderItem)}
        </section>
      )}

      {finished.length > 0 && (
        <section className="stack">
          <h2>Сделано</h2>
          {finished.map(renderItem)}
        </section>
      )}
    </main>
  )
}
