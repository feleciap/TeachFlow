import { useState } from 'react'
import { addEnrollment, getEnrollments, getSlots, removeEnrollment } from '../api/schedule'
import { addDays, formatShortDay, toDateKey, weekdaysFull } from '../dates'
import { useLoad } from '../hooks/useLoad'
import { useSubmit } from '../hooks/useSubmit'

/** Постоянное время ученика: учитель закрепляет за ним слот из недельного расписания, и занятия
 * появляются каждую неделю сами. Разовое занятие записывается отдельно. */
export function EnrollmentsCard({ studentId, onChanged }: { studentId: number; onChanged(): void }) {
  const fixed = useLoad(() => getEnrollments(studentId), `enr-${studentId}`)
  const slots = useLoad(getSlots, 'enr-slots')
  const { pending, error, run } = useSubmit()
  const [picked, setPicked] = useState('')
  // Срок в днях; 0 — без срока.
  const [period, setPeriod] = useState('30')
  const [confirmId, setConfirmId] = useState<number | null>(null)

  const days = weekdaysFull()
  const taken = new Set((fixed.data ?? []).map((item) => `${item.weekday}|${item.start}`))
  const options = (slots.data ?? []).filter((slot) => !taken.has(`${slot.weekday}|${slot.start}`))

  function refresh() {
    fixed.reload()
    onChanged()
  }

  return (
    <section className="card stack">
      <h2>Постоянное время</h2>
      <p className="hint">
        Закрепите за учеником время из вашего недельного расписания на месяц или другой срок: занятия будут
        появляться каждую неделю сами до конца срока. Неделю можно пропустить, отменив одно занятие. Прошедшие занятия и оплата не меняются.
      </p>

      {fixed.data?.length === 0 && <p className="hint">Пока ничего не закреплено.</p>}

      {fixed.data?.map((item) => (
        <div className="row row-between" key={item.id}>
          <strong>
            {days[item.weekday]}, {item.start}
            {item.end ? `–${item.end}` : ''}
            <span className="hint">{item.until ? ` · до ${formatShortDay(item.until)}` : ' · без срока'}</span>
          </strong>
          {confirmId === item.id ? (
            <button
              className="button-danger"
              type="button"
              disabled={pending}
              onClick={() =>
                void run(async () => {
                  await removeEnrollment(item.id)
                  setConfirmId(null)
                  refresh()
                })
              }
            >
              Точно открепить
            </button>
          ) : (
            <button className="button-quiet" type="button" onClick={() => setConfirmId(item.id)}>
              Открепить
            </button>
          )}
        </div>
      ))}

      {slots.data && options.length === 0 && (
        <p className="hint">
          {slots.data.length === 0
            ? 'Сначала добавьте занятия в недельное расписание на вкладке «Время».'
            : 'Все занятия недельного расписания уже закреплены.'}
        </p>
      )}

      {options.length > 0 && (
        <div className="stack">
          <div className="field">
            <label className="field-label" htmlFor="enr-slot">
              Закрепить время
            </label>
            <select id="enr-slot" value={picked} onChange={(event) => setPicked(event.target.value)}>
              <option value="">Выберите день и время</option>
              {options.map((slot) => (
                <option key={`${slot.weekday}|${slot.start}`} value={`${slot.weekday}|${slot.start}`}>
                  {days[slot.weekday]}, {slot.start}–{slot.end}
                </option>
              ))}
            </select>
          </div>

          <div className="field">
            <label className="field-label" htmlFor="enr-period">
              На какой срок
            </label>
            <select id="enr-period" value={period} onChange={(event) => setPeriod(event.target.value)}>
              <option value="14">2 недели</option>
              <option value="30">1 месяц</option>
              <option value="60">2 месяца</option>
              <option value="90">3 месяца</option>
              <option value="0">Без срока (пока не открепите)</option>
            </select>
          </div>

          <button
            className="button"
            type="button"
            disabled={pending || picked === ''}
            onClick={() =>
              void run(async () => {
                const [weekday, start] = picked.split('|')
                const days = Number(period)

                await addEnrollment(studentId, {
                  weekday: Number(weekday),
                  start,
                  until: days > 0 ? addDays(toDateKey(new Date()), days) : undefined,
                })
                setPicked('')
                refresh()
              })
            }
          >
            {pending ? 'Закрепляем…' : 'Закрепить на срок'}
          </button>
        </div>
      )}

      {(error || fixed.error) && (
        <p className="alert" role="alert">
          {error ?? fixed.error}
        </p>
      )}
    </section>
  )
}
