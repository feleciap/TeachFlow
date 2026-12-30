import { useLayoutEffect, useRef, type CSSProperties } from 'react'
import { staggerIn } from '../motion'

export interface BigButton {
  id: string
  title: string
  hint: string
  icon: string
  /** Цвет плитки: имя из --tone-*. */
  tone?: string
  /** Число-метка справа, например новые запросы. */
  badge?: number
}

/** Три большие кнопки главного экрана. */
export function BigButtons({ items, onPick }: { items: BigButton[]; onPick(id: string): void }) {
  const box = useRef<HTMLDivElement>(null)

  // Только при появлении экрана, не при каждом обновлении данных.
  useLayoutEffect(() => {
    if (box.current) staggerIn(Array.from(box.current.children))
  }, [])

  return (
    <div className="bigbuttons" ref={box}>
      {items.map((item) => (
        <button
          className="bigbutton"
          type="button"
          key={item.id}
          style={item.tone ? ({ '--tone': `var(--tone-${item.tone})` } as CSSProperties) : undefined}
          onClick={() => onPick(item.id)}
        >
          <span className="bigbutton-icon" aria-hidden="true">
            {item.icon}
          </span>
          <span className="bigbutton-text">
            <strong>{item.title}</strong>
            <span className="hint">{item.hint}</span>
          </span>
          {item.badge ? <span className="bigbutton-badge">{item.badge}</span> : null}
        </button>
      ))}
    </div>
  )
}

/** Кнопка «Назад» над вложенным экраном. */
export function BackBar({ label, onBack }: { label: string; onBack(): void }) {
  return (
    <div className="backbar">
      <button className="button-quiet" type="button" onClick={onBack}>
        ← {label}
      </button>
    </div>
  )
}
