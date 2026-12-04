import { useId, type TextareaHTMLAttributes } from 'react'

interface TextAreaProps extends Omit<TextareaHTMLAttributes<HTMLTextAreaElement>, 'onChange'> {
  label: string
  value: string
  onChange(value: string): void
}

export function TextArea({ label, value, onChange, ...props }: TextAreaProps) {
  const id = useId()

  return (
    <div className="field">
      <label className="field-label" htmlFor={id}>
        {label}
      </label>
      <textarea id={id} value={value} onChange={(event) => onChange(event.target.value)} {...props} />
    </div>
  )
}
