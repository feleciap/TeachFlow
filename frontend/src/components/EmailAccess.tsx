import { useState, type FormEvent } from 'react'
import { requestEmailLink } from '../api/auth'
import { useAuth } from '../auth/useAuth'
import { useSubmit } from '../hooks/useSubmit'
import { useI18n } from '../i18n/useI18n'
import { CodeForm } from './CodeForm'
import { TextField } from './TextField'

/** Запасной вход: привязать почту к аккаунту, чтобы заходить без Telegram. */
export function EmailAccess() {
  const { user, requestEmail, confirmEmail } = useAuth()
  const { t } = useI18n()
  const { pending, error, run } = useSubmit()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [waitingCode, setWaitingCode] = useState(false)

  if (user?.email) {
    return (
      <section className="card stack">
        <h2>{t('emailAccess.title')}</h2>
        <p className="lead">{t('emailAccess.enabled', { email: user.email })}</p>
      </section>
    )
  }

  if (waitingCode) {
    return (
      <section className="stack">
        <h2>{t('emailAccess.confirmTitle')}</h2>
        <CodeForm
          email={email}
          submitLabel={t('emailAccess.confirm')}
          onSubmit={(code) => confirmEmail(email, code)}
          onResend={() => requestEmailLink(email, password)}
          onBack={() => setWaitingCode(false)}
        />
      </section>
    )
  }

  function handleSubmit(event: FormEvent) {
    event.preventDefault()

    void run(async () => {
      await requestEmail(email, password)
      setWaitingCode(true)
    })
  }

  return (
    <form className="card stack" onSubmit={handleSubmit}>
      <h2>{t('emailAccess.title')}</h2>
      <p className="lead">{t('emailAccess.lead')}</p>

      <TextField
        label={t('login.email')}
        type="email"
        value={email}
        onChange={setEmail}
        autoComplete="email"
        inputMode="email"
        required
      />
      <TextField
        label={t('login.passwordNew')}
        type="password"
        value={password}
        onChange={setPassword}
        autoComplete="new-password"
        minLength={8}
        maxLength={128}
        required
      />

      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}

      <button className="button" type="submit" disabled={pending}>
        {pending ? t('emailAccess.sending') : t('emailAccess.getCode')}
      </button>
    </form>
  )
}
