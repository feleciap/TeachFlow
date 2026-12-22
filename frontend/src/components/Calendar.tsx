import { formatMonth, toDateKey, weekdaysShort } from '../dates'
import { useI18n } from '../i18n/useI18n'

export interface DayMark {
  /** Есть свободное время. */
  free: boolean
  /** Сколько записей в этот день (у учителя все, у клиента свои). */
  bookings: number
  /** Выходной день. */
  off?: boolean
}

interface CalendarProps {
  year: number
  month: number
  selected: string
  marks: Record<string, DayMark | undefined>
  onSelect(day: string): void
  onMonthChange(delta: number): void
}

export function Calendar({ year, month, selected, marks, onSelect, onMonthChange }: CalendarProps) {
  const { t } = useI18n()
  const today = toDateKey(new Date())
  const daysInMonth = new Date(year, month + 1, 0).getDate()
  // getDay(): 0 = воскресенье, а неделя у нас начинается с понедельника.
  const offset = (new Date(year, month, 1).getDay() + 6) % 7

  const days = Array.from({ length: daysInMonth }, (_, index) =>
    toDateKey(new Date(year, month, index + 1)),
  )

  return (
    <section className="calendar" aria-label={t('calendar.label')}>
      <div className="calendar-head">
        <button
          className="calendar-nav"
          type="button"
          onClick={() => onMonthChange(-1)}
          aria-label={t('calendar.prev')}
        >
          ‹
        </button>
        <h2 aria-live="polite">{formatMonth(year, month)}</h2>
        <button
          className="calendar-nav"
          type="button"
          onClick={() => onMonthChange(1)}
          aria-label={t('calendar.next')}
        >
          ›
        </button>
      </div>

      <div className="calendar-grid">
        {weekdaysShort().map((name) => (
          <span className="calendar-weekday" key={name}>
            {name}
          </span>
        ))}

        {Array.from({ length: offset }, (_, index) => (
          <span key={`gap-${index}`} />
        ))}

        {days.map((day) => {
          const mark = marks[day]
          const classes = ['calendar-day']

          if (day === selected) classes.push('is-selected')
          if (day === today) classes.push('is-today')
          if (day < today) classes.push('is-past')
          if (mark?.off) classes.push('is-off')

          return (
            <button
              className={classes.join(' ')}
              type="button"
              key={day}
              onClick={() => onSelect(day)}
              aria-pressed={day === selected}
              aria-label={`${Number(day.slice(8))}${mark?.off ? `, ${t('calendar.off')}` : ''}${mark?.free ? `, ${t('calendar.free')}` : ''}${
                mark?.bookings ? `, ${t('calendar.bookings', { n: mark.bookings })}` : ''
              }`}
            >
              <span>{Number(day.slice(8))}</span>
              <span className="calendar-dots" aria-hidden="true">
                {mark?.free && <i className="dot dot-free" />}
                {mark?.bookings ? <i className="dot dot-booked" /> : null}
              </span>
            </button>
          )
        })}
      </div>

      <p className="calendar-legend">
        <span>
          <i className="dot dot-free" /> {t('calendar.legendFree')}
        </span>
        <span>
          <i className="dot dot-booked" /> {t('calendar.legendBooked')}
        </span>
      </p>
    </section>
  )
}
