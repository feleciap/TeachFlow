import { useState, type FormEvent } from 'react'
import { createHomework, deleteHomework, getStudentOverview, setHomeworkDone } from '../api/learning'
import { addPayment, removePayment, setPayment } from '../api/schedule'
import type { StudentOverview } from '../types'
import { BigButtons, type BigButton } from '../components/BigButtons'
import { StudentManage } from '../components/StudentManage'
import { EnrollmentsCard } from '../components/EnrollmentsCard'
import { TextArea } from '../components/TextArea'
import { TextField } from '../components/TextField'
import { Thread } from '../components/Thread'
import { dateOf, formatShortDay, timeOf } from '../dates'
import { useLoad } from '../hooks/useLoad'
import { useSubmit } from '../hooks/useSubmit'
import { bookingStatusLabel, formatMoney, studentName } from '../roles'
import type { Booking, StudentHomework } from '../types'
import { useI18n } from '../i18n/useI18n'
import { useWorkspace } from '../workspace/useWorkspace'

const LESSONS_SHOWN = 15

/** Страница одного ученика: сверху состояние и оплата, ниже три кнопки: расписание, домашка, комментарии. */
export function StudentPage({ studentId, onBack }: { studentId: number; onBack(): void }) {
  const { isStaff } = useWorkspace()
  const { t } = useI18n()
  const [view, setView] = useState<'schedule' | 'homework' | 'comments' | 'payment' | null>(null)
  const overview = useLoad(() => getStudentOverview(studentId), String(studentId))
  const [showAll, setShowAll] = useState(false)

  const data = overview.data

  const lessons = data ? (showAll ? data.lessons : data.lessons.slice(0, LESSONS_SHOWN)) : []

  // Задания можно задавать к занятиям, на которые ученик записан и которые не отменены.
  const homeworkLessons = (data?.lessons ?? []).filter(
    (booking) => booking.status === 'confirmed' || booking.status === 'completed' || booking.status === 'pending',
  )

  const buttons: BigButton[] = [
    { id: 'schedule', tone: 'schedule', icon: '📅', title: t('hub.schedule'), hint: t('hub.scheduleHint') },
    { id: 'homework', tone: 'homework', icon: '📚', title: t('hub.homework'), hint: t('hub.homeworkHint') },
    { id: 'comments', tone: 'comments', icon: '💬', title: t('hub.comments'), hint: t('hub.commentsHint') },
    { id: 'payment', tone: 'money', icon: '💰', title: t('hub.payment'), hint: t('hub.paymentHint') },
  ]

  return (
    <main className="screen">
      <header className="stack">
        <div className="screen-top">
          <span className="brand">TeachFlow</span>
          <button className="button-quiet" type="button" onClick={view ? () => setView(null) : onBack}>
            ← {t('hub.back')}
          </button>
        </div>
        <p className="hint">{t('student.label')}</p>
        <h1>{data ? studentName(data.student) : t('student.label')}</h1>
        {data?.birth_year && <p className="hint">Год рождения: {data.birth_year}</p>}
        {isStaff && data?.staff_note && <p className="hint">Заметка: {data.staff_note}</p>}
      </header>

      {overview.error && (
        <p className="alert" role="alert">
          {overview.error}
        </p>
      )}

      {overview.loading && <p className="hint">Загружаем…</p>}

      {data && (
        <>
          <section className="card stack">
            {data.debt > 0 ? (
              <p>
                Долг: <strong>{formatMoney(data.debt)}</strong>{' '}
                <span className="hint">за {data.unpaid_count} занятий</span>
              </p>
            ) : data.credit > 0 ? (
              <p className="done-mark">✓ Долгов нет, аванс {formatMoney(data.credit)}</p>
            ) : (
              <p className="done-mark">✓ Долгов нет</p>
            )}
          </section>

          {view === null && (
            <>
              <BigButtons items={buttons} onPick={(id) => setView(id as 'schedule' | 'homework' | 'comments' | 'payment')} />
              {isStaff && <StudentManage studentId={studentId} onArchived={onBack} />}
            </>
          )}

          {view === 'schedule' && (
            <>
              {isStaff && <EnrollmentsCard studentId={studentId} onChanged={overview.reload} />}

              <section className="card stack">
                <h2>{t('hub.schedule')}</h2>
                {data.lessons.length === 0 && <p className="hint">Занятий пока нет.</p>}

                {lessons.map((booking) => (
                  <LessonRow key={booking.id} booking={booking} staff={isStaff} onChanged={overview.reload} />
                ))}

                {!showAll && data.lessons.length > LESSONS_SHOWN && (
                  <button className="button-quiet" type="button" onClick={() => setShowAll(true)}>
                    Показать все ({data.lessons.length})
                  </button>
                )}
              </section>
            </>
          )}

          {view === 'homework' && (
            <section className="card stack">
              <h2>{t('hub.homework')}</h2>
              {data.homework.length === 0 && <p className="hint">Заданий пока нет.</p>}

              {data.homework.map((item) => (
                <HomeworkRow
                  key={item.id}
                  item={item}
                  studentId={studentId}
                  staff={isStaff}
                  onChanged={overview.reload}
                />
              ))}

              {isStaff && (
                <HomeworkForm studentId={studentId} lessons={homeworkLessons} onAdded={overview.reload} />
              )}
            </section>
          )}

          {view === 'payment' && (
            <PaymentView data={data} studentId={studentId} staff={isStaff} onChanged={overview.reload} />
          )}

          {view === 'comments' && (
            <section className="card stack">
              <h2>{t('hub.comments')}</h2>
              <Thread studentId={studentId} />
            </section>
          )}
        </>
      )}
    </main>
  )
}

function LessonRow({
  booking,
  staff,
  onChanged,
}: {
  booking: Booking
  staff: boolean
  onChanged(): void
}) {
  const { pending, error, run } = useSubmit()
  const [price, setPrice] = useState<string | null>(null)

  const counts = booking.status === 'confirmed' || booking.status === 'completed'

  return (
    <article className="booking">
      <div className="booking-head">
        <strong>
          {formatShortDay(dateOf(booking.start))}, {timeOf(booking.start)}–{timeOf(booking.end)}
        </strong>
        <span className={`status status-${booking.status}`}>{bookingStatusLabel(booking.status)}</span>
      </div>

      {booking.lesson_title && <p className="hint">{booking.lesson_title}</p>}

      {counts && booking.price !== null && (
        <p className={booking.paid ? 'done-mark' : undefined}>
          {formatMoney(booking.price)} · {booking.paid ? 'оплачено' : 'не оплачено'}
        </p>
      )}

      {staff && counts && (
        <div className="stack">
          <TextField
            label="Цена этого занятия, ₽"
            value={price ?? (booking.price?.toString() ?? '')}
            onChange={setPrice}
            inputMode="numeric"
          />

          {error && (
            <p className="alert" role="alert">
              {error}
            </p>
          )}

          <div className="booking-actions">
            {price !== null && /^\d+$/.test(price.trim()) && Number(price) !== booking.price && (
              <button
                className="button-quiet"
                type="button"
                disabled={pending}
                onClick={() =>
                  void run(async () => {
                    await setPayment(booking.id, { price: Number(price) })
                    setPrice(null)
                    onChanged()
                  })
                }
              >
                Сохранить цену
              </button>
            )}
          </div>
        </div>
      )}
    </article>
  )
}

function HomeworkRow({
  item,
  studentId,
  staff,
  onChanged,
}: {
  item: StudentHomework
  studentId: number
  staff: boolean
  onChanged(): void
}) {
  const { pending, error, run } = useSubmit()
  const [confirm, setConfirm] = useState(false)

  return (
    <article className="homework">
      <div className="booking-head">
        <strong>{formatShortDay(dateOf(item.lesson_start))}</strong>
        <span className="hint">{item.group ? 'Всей группе' : 'Лично ученику'}</span>
      </div>

      <p>{item.text}</p>

      {item.due_date && <span className="hint">Сдать до {formatShortDay(item.due_date)}</span>}

      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}

      {staff ? (
        <>
          <span className={item.done ? 'done-mark' : 'hint'}>{item.done ? '✓ Сделано' : '○ Пока не отмечено'}</span>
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
        </>
      ) : (
        <div className="booking-actions">
          <button
            className={item.done ? 'button-quiet' : 'button button-small'}
            type="button"
            disabled={pending}
            onClick={() =>
              void run(async () => {
                await setHomeworkDone(item.id, studentId, !item.done)
                onChanged()
              })
            }
          >
            {item.done ? '✓ Сделано (снять отметку)' : 'Отметить «сделано»'}
          </button>
        </div>
      )}
    </article>
  )
}

function HomeworkForm({
  studentId,
  lessons,
  onAdded,
}: {
  studentId: number
  lessons: Booking[]
  onAdded(): void
}) {
  const { pending, error, run } = useSubmit()
  const [open, setOpen] = useState(false)
  const [picked, setPicked] = useState<string | null>(null)
  const [text, setText] = useState('')
  const [dueDate, setDueDate] = useState('')

  if (lessons.length === 0) {
    return <p className="hint">Задание можно задать, когда у ученика есть занятие.</p>
  }

  if (!open) {
    return (
      <button className="button-quiet" type="button" onClick={() => setOpen(true)}>
        Задать домашнее задание
      </button>
    )
  }

  // Пока человек не выбрал, предлагаем ближайшее по списку (самое свежее занятие).
  const start = picked ?? lessons[0].start

  function handleSubmit(event: FormEvent) {
    event.preventDefault()

    void run(async () => {
      await createHomework({
        start,
        student_id: studentId,
        text: text.trim(),
        due_date: dueDate || undefined,
      })
      setText('')
      setDueDate('')
      setPicked(null)
      setOpen(false)
      onAdded()
    })
  }

  return (
    <form className="stack" onSubmit={handleSubmit}>
      <h3>Новое задание</h3>

      <div className="field">
        <label className="field-label" htmlFor="hw-lesson">
          К какому занятию
        </label>
        <select id="hw-lesson" value={start} onChange={(event) => setPicked(event.target.value)}>
          {lessons.map((booking) => (
            <option key={booking.id} value={booking.start}>
              {formatShortDay(dateOf(booking.start))}, {timeOf(booking.start)}
            </option>
          ))}
        </select>
      </div>

      <TextArea label="Что задать" value={text} onChange={setText} maxLength={2000} required />
      <TextField label="Сдать до (необязательно)" type="date" value={dueDate} onChange={setDueDate} />

      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}

      <button className="button" type="submit" disabled={pending || text.trim() === ''}>
        {pending ? 'Сохраняем…' : 'Задать'}
      </button>
      <button className="button-quiet" type="button" onClick={() => setOpen(false)}>
        Отмена
      </button>
    </form>
  )
}

function PaymentView({
  data,
  studentId,
  staff,
  onChanged,
}: {
  data: StudentOverview
  studentId: number
  staff: boolean
  onChanged(): void
}) {
  const { workspace } = { workspace: useWorkspace().current }
  const { pending, error, run } = useSubmit()
  const [amount, setAmount] = useState('')
  const [note, setNote] = useState('')

  const valid = /^\d+$/.test(amount.trim()) && Number(amount) > 0
  const priced = data.lessons.filter(
    (b) => (b.status === 'confirmed' || b.status === 'completed') && b.price !== null,
  )
  const past = priced.filter((b) => new Date(b.start) <= new Date())

  return (
    <>
      <section className="card stack">
        <h2>Оплата</h2>
        {workspace?.lesson_price != null && (
          <p>
            Цена занятия: <strong>{formatMoney(workspace.lesson_price)}</strong>
          </p>
        )}
        <p>
          Проведено занятий: <strong>{past.length}</strong>, на сумму <strong>{formatMoney(data.charged)}</strong>
        </p>
        <p>
          Оплачено всего: <strong>{formatMoney(data.paid_total)}</strong>
        </p>
        {data.debt > 0 ? (
          <p className="alert">
            Итого должны: <strong>{formatMoney(data.debt)}</strong> (не оплачено занятий: {data.unpaid_count})
          </p>
        ) : (
          <p className="done-mark">
            ✓ Долгов нет{data.credit > 0 ? `, аванс ${formatMoney(data.credit)}` : ''}
          </p>
        )}
        <p className="hint">
          Внесённые деньги закрывают самые ранние занятия по порядку. Если на очередное занятие не хватает, оно
          и все следующие остаются неоплаченными.
        </p>
      </section>

      {staff && (
        <form
          className="card stack"
          onSubmit={(event: FormEvent) => {
            event.preventDefault()
            void run(async () => {
              await addPayment(studentId, { amount: Number(amount), note: note.trim() || undefined })
              setAmount('')
              setNote('')
              onChanged()
            })
          }}
        >
          <h2>Внести оплату</h2>
          <TextField label="Сумма, ₽" value={amount} onChange={setAmount} inputMode="numeric" required />
          <TextField label="Заметка (необязательно)" value={note} onChange={setNote} maxLength={200} />

          {error && (
            <p className="alert" role="alert">
              {error}
            </p>
          )}

          <button className="button" type="submit" disabled={pending || !valid}>
            {pending ? 'Сохраняем…' : 'Внести'}
          </button>
        </form>
      )}

      <section className="card stack">
        <h2>Внесённые оплаты</h2>
        {data.payments.length === 0 && <p className="hint">Оплат пока нет.</p>}
        {data.payments.map((payment) => (
          <div className="row row-between" key={payment.id}>
            <div className="child-info">
              <strong>{formatMoney(payment.amount)}</strong>
              <span className="hint">
                {formatShortDay(dateOf(payment.created_at))}
                {payment.note ? ` · ${payment.note}` : ''}
              </span>
            </div>
            {staff && (
              <button
                className="button-quiet"
                type="button"
                disabled={pending}
                onClick={() =>
                  void run(async () => {
                    await removePayment(payment.id)
                    onChanged()
                  })
                }
              >
                Удалить
              </button>
            )}
          </div>
        ))}
      </section>
    </>
  )
}
