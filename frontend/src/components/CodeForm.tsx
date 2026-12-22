import { useEffect, useState, type FormEvent, type ReactNode } from 'react'
import { useSubmit } from '../hooks/useSubmit'
import { useI18n } from '../i18n/useI18n'
import { TextField } from './TextField'

interface CodeFormProps {
  email: string
  submitLabel: string
  onSubmit(code: string): Promise<void>
  /** Если не передан, кнопки «Отправить код ещё раз» нет. */
  onResend?: () => Promise<void>
  onBack(): void
  /** Дополнительные поля формы (например, новый пароль). */
  children?: ReactNode
}

const RESEND_SECONDS = 60

/** Ввод кода из письма. */
export function CodeForm({ email, submitLabel, onSubmit, onResend, onBack, children }: CodeFormProps) {
  const { t } = useI18n()
  const { pending, error, run } = useSubmit()
  const resend = useSubmit()
  const [code, setCode] = useState('')
  const [left, setLeft] = useState(RESEND_SECONDS)

  useEffect(() => {
    if (left <= 0) return

    const timer = window.setTimeout(() => setLeft((value) => value - 1), 1000)

    return () => window.clearTimeout(timer)
  }, [left])

  function handleSubmit(event: FormEvent) {
    event.preventDefault()

    void run(() => onSubmit(code.trim()))
  }

  function handleResend() {
    if (!onResend) return

    void resend.run(async () => {
      await onResend()
      setLeft(RESEND_SECONDS)
    })
  }

  return (
    <form className="card stack" onSubmit={handleSubmit}>
      <p className="lead">
        {t('code.sent', { email })}
      </p>

      <TextField
        label={t('code.label')}
        value={code}
        onChange={(value) => setCode(value.replace(/\D/g, '').slice(0, 6))}
        inputMode="numeric"
        autoComplete="one-time-code"
        maxLength={6}
        required
      />

      {children}

      {(error || resend.error) && (
        <p className="alert" role="alert">
          {error ?? resend.error}
        </p>
      )}

      <button className="button" type="submit" disabled={pending || code.length < 4}>
        {pending ? t('code.checking') : submitLabel}
      </button>

      {onResend && (
        <button
          className="button-quiet"
          type="button"
          disabled={left > 0 || resend.pending}
          onClick={handleResend}
        >
          {left > 0 ? t('code.resendIn', { n: left }) : t('code.resend')}
        </button>
      )}

      <button className="button-quiet" type="button" onClick={onBack}>
        {t('code.changeEmail')}
      </button>
    </form>
  )
}
