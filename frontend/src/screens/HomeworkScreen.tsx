import { getMyHomework } from '../api/learning'
import { addDays, formatShortDay, timeOf, toDateKey } from '../dates'
import { useLoad } from '../hooks/useLoad'
import { HomeworkDoneControl } from '../components/HomeworkDoneControl'
import { PhotoGallery } from '../components/PhotoGallery'
import { studentName } from '../roles'
import type { HomeworkParent } from '../types'
import { Brand } from '../components/Logo'

/** Родитель: домашние задания детей за последний месяц и на месяц вперёд. */
export function HomeworkScreen() {
  const today = toDateKey(new Date())
  const homework = useLoad(() => getMyHomework(addDays(today, -30), addDays(today, 30)), today)

  const items = homework.data ?? []
  const open = items.filter((item) => !item.done)
  const finished = items.filter((item) => item.done)

  // Имя ребёнка показываем, только если детей несколько.
  const manyChildren = new Set(items.map((item) => item.student.id)).size > 1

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

        <PhotoGallery photos={item.photos} />

        <HomeworkDoneControl
          homeworkId={item.id}
          studentId={item.student.id}
          done={item.done}
          answerPhotos={item.answer_photos}
          onChanged={homework.reload}
        />
      </article>
    )
  }

  return (
    <main className="screen">
      <header className="stack">
        <Brand size={26} />
        <h1>Задания</h1>
        <p className="lead">Домашние задания, которые учитель выдал после занятий.</p>
      </header>

      {homework.error && (
        <p className="alert" role="alert">
          {homework.error}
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
