import { useState, type FormEvent } from 'react'
import { useAuth } from '../auth/useAuth'
import { RoleOptions } from '../components/RoleOptions'
import { TextField } from '../components/TextField'
import { useSubmit } from '../hooks/useSubmit'
import type { Role } from '../types'

type Mode = 'login' | 'register'

export function LoginScreen({ onBack }: { onBack?: () => void }) {
  const { signInWithEmail, signUpWithEmail, telegramError, inTelegram } = useAuth()
  const { pending, error, run } = useSubmit()

  const [mode, setMode] = useState<Mode>('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [firstName, setFirstName] = useState('')
  const [lastName, setLastName] = useState('')
  const [role, setRole] = useState<Role | null>(null)

  const isRegister = mode === 'register'

  function handleSubmit(event: FormEvent) {
    event.preventDefault()

    void run(async () => {
      if (isRegister) {
        if (!role) return

        await signUpWithEmail({
          email,
          password,
          first_name: firstName.trim(),
          last_name: lastName.trim() || undefined,
          role,
        })
      } else {
        await signInWithEmail(email, password)
      }
    })
  }

  return (
    <main className="screen">
      <header className="stack">
        <div className="screen-top">
          <span className="brand">TeachFlow</span>
          {onBack && (
            <button className="button-quiet" type="button" onClick={onBack}>
              К расписанию
            </button>
          )}
        </div>
        <h1>{isRegister ? 'Создайте аккаунт' : 'Войдите в аккаунт'}</h1>
        <p className="lead">
          {inTelegram
            ? 'Войти через Telegram не получилось. Можно использовать почту.'
            : 'Откройте TeachFlow в Telegram или войдите по почте.'}
        </p>
      </header>

      {telegramError && (
        <p className="alert" role="alert">
          {telegramError}
        </p>
      )}

      <form className="card stack" onSubmit={handleSubmit}>
        {isRegister && (
          <>
            <TextField
              label="Имя"
              value={firstName}
              onChange={setFirstName}
              autoComplete="given-name"
              maxLength={100}
              required
            />
            <TextField
              label="Фамилия (необязательно)"
              value={lastName}
              onChange={setLastName}
              autoComplete="family-name"
              maxLength={100}
            />
          </>
        )}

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
          label={isRegister ? 'Пароль (не короче 8 символов)' : 'Пароль'}
          type="password"
          value={password}
          onChange={setPassword}
          autoComplete={isRegister ? 'new-password' : 'current-password'}
          minLength={isRegister ? 8 : undefined}
          maxLength={128}
          required
        />

        {isRegister && (
          <fieldset className="fieldset">
            <legend className="field-label">Кто вы в TeachFlow</legend>
            <RoleOptions value={role} onChange={setRole} />
          </fieldset>
        )}

        {error && (
          <p className="alert" role="alert">
            {error}
          </p>
        )}

        <button className="button" type="submit" disabled={pending}>
          {pending
            ? isRegister
              ? 'Создаём аккаунт…'
              : 'Входим…'
            : isRegister
              ? 'Создать аккаунт'
              : 'Войти'}
        </button>
      </form>

      <button
        className="button-quiet"
        type="button"
        onClick={() => setMode(isRegister ? 'login' : 'register')}
      >
        {isRegister ? 'Уже есть аккаунт? Войти' : 'Нет аккаунта? Создать'}
      </button>
    </main>
  )
}
