export interface BigButton {
  id: string
  title: string
  hint: string
  icon: string
}

/** Три большие кнопки главного экрана. */
export function BigButtons({ items, onPick }: { items: BigButton[]; onPick(id: string): void }) {
  return (
    <div className="bigbuttons">
      {items.map((item) => (
        <button className="bigbutton" type="button" key={item.id} onClick={() => onPick(item.id)}>
          <span className="bigbutton-icon" aria-hidden="true">
            {item.icon}
          </span>
          <span className="bigbutton-text">
            <strong>{item.title}</strong>
            <span className="hint">{item.hint}</span>
          </span>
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
