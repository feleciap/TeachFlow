import { useState, type FormEvent } from 'react'
import { requestEmailLink } from '../api/auth'
import { useAuth } from '../auth/useAuth'
import { useSubmit } from '../hooks/useSubmit'
import { CodeForm } from './CodeForm'
import { TextField } from './TextField'

/** Запасной вход: привязать почту к аккаунту, чтобы заходить без Telegram. */
export function EmailAccess() {
  const { user, requestEmail, confirmEmail } = useAuth()
  const { pending, error, run } = useSubmit()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [waitingCode, setWaitingCode] = useState(false)

  if (user?.email) {
    return (
      <section className="card stack">
        <h2>Вход по почте</h2>
        <p className="lead">
          Включён для {user.email}. Если Telegram не откроется, войдите с этой почтой на сайте.
        </p>
      </section>
    )
  }

  if (waitingCode) {
    return (
      <section className="stack">
        <h2>Подтвердите почту</h2>
        <CodeForm
          email={email}
          submitLabel="Подтвердить"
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
      <h2>Вход по почте</h2>
      <p className="lead">
        Добавьте почту и пароль, чтобы заходить в TeachFlow, даже если Telegram недоступен. Мы пришлём
        код для подтверждения.
      </p>

      <TextField
        label="Почта"
        type="email"
        value={email}
        onChange={setEmail}
        autoComplete="email"
        inputMode="email"
        required
      />
      <TextField
        label="Пароль (не короче 8 символов)"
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
        {pending ? 'Отправляем…' : 'Получить код'}
      </button>
    </form>
  )
}
