const HOURS = Array.from({ length: 24 }, (_, i) => String(i).padStart(2, '0'))
const MINUTES = Array.from({ length: 12 }, (_, i) => String(i * 5).padStart(2, '0'))

/** Время в 24-часовом формате: часы и минуты (шаг 5 минут). Не зависит от настроек телефона (там может быть AM/PM). */
export function TimeInput({
  id,
  label,
  value,
  onChange,
}: {
  id?: string
  label?: string
  value: string
  onChange(next: string): void
}) {
  const [hour = '09', minute = '00'] = value.split(':')
  // Если у занятия минуты вне шага (например 14:17), не теряем их.
  const minutes = MINUTES.includes(minute) ? MINUTES : [...MINUTES, minute].sort()

  return (
    <div className="field">
      {label && (
        <span className="field-label" id={id ? `${id}-label` : undefined}>
          {label}
        </span>
      )}
      <div className="time-input" role="group" aria-labelledby={label && id ? `${id}-label` : undefined}>
        <select id={id} aria-label="Часы" value={hour} onChange={(event) => onChange(`${event.target.value}:${minute}`)}>
          {HOURS.map((h) => (
            <option key={h} value={h}>
              {h}
            </option>
          ))}
        </select>
        <span aria-hidden="true">:</span>
        <select aria-label="Минуты" value={minute} onChange={(event) => onChange(`${hour}:${event.target.value}`)}>
          {minutes.map((m) => (
            <option key={m} value={m}>
              {m}
            </option>
          ))}
        </select>
      </div>
    </div>
  )
}
