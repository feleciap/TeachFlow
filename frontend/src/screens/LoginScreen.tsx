import { useState, type FormEvent } from 'react'
import { forgotPassword, resendRegistrationCode, resetPassword } from '../api/auth'
import { useAuth } from '../auth/useAuth'
import { CodeForm } from '../components/CodeForm'
import { TextField } from '../components/TextField'
import { useSubmit } from '../hooks/useSubmit'
import { getPendingInvite } from '../invite'

type Mode = 'login' | 'register' | 'verify' | 'forgot' | 'reset'

export function LoginScreen({ onBack }: { onBack?: () => void }) {
  const { signInWithEmail, signInWithTelegram, startSignUp, finishSignUp, telegramError, inTelegram } =
    useAuth()
  const { pending, error, run } = useSubmit()

  const [mode, setMode] = useState<Mode>('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [firstName, setFirstName] = useState('')
  const [lastName, setLastName] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [notice, setNotice] = useState<string | null>(null)

  const hasInvite = getPendingInvite() !== null

  function handleSubmit(event: FormEvent) {
    event.preventDefault()

    void run(async () => {
      if (mode === 'register') {
        await startSignUp({
          email,
          password,
          first_name: firstName.trim(),
          last_name: lastName.trim() || undefined,
        })
        setMode('verify')
      } else if (mode === 'forgot') {
        await forgotPassword(email)
        setMode('reset')
      } else {
        await signInWithEmail(email, password)
      }
    })
  }

  const titles: Record<Mode, string> = {
    login: 'Войдите в аккаунт',
    register: 'Создайте аккаунт',
    verify: 'Подтвердите почту',
    forgot: 'Восстановление пароля',
    reset: 'Новый пароль',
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
        <h1>{titles[mode]}</h1>
        {mode === 'login' && (
          <p className="lead">
            {inTelegram
              ? 'Войдите через Telegram или по почте.'
              : 'Откройте TeachFlow в Telegram или войдите по почте.'}
          </p>
        )}
        {hasInvite && (mode === 'login' || mode === 'register') && (
          <p className="notice">
            Вас пригласили в TeachFlow. Войдите или создайте аккаунт, и приглашение примется
            автоматически.
          </p>
        )}
      </header>

      {telegramError && (
        <p className="alert" role="alert">
          {telegramError}
        </p>
      )}

      {notice && <p className="notice">{notice}</p>}

      {mode === 'login' && inTelegram && (
        <TelegramButton onClick={signInWithTelegram} />
      )}

      {mode === 'verify' && (
        <CodeForm
          email={email}
          submitLabel="Подтвердить и войти"
          onSubmit={(code) => finishSignUp(email, code)}
          onResend={() => resendRegistrationCode(email)}
          onBack={() => setMode('register')}
        />
      )}

      {mode === 'reset' && (
        <CodeForm
          email={email}
          submitLabel="Сменить пароль"
          onSubmit={async (code) => {
            await resetPassword(email, code, newPassword)
            setPassword('')
            setNotice('Пароль изменён. Войдите с новым паролем.')
            setMode('login')
          }}
          onBack={() => setMode('forgot')}
        >
          <TextField
            label="Новый пароль (не короче 8 символов)"
            type="password"
            value={newPassword}
            onChange={setNewPassword}
            autoComplete="new-password"
            minLength={8}
            maxLength={128}
            required
          />
        </CodeForm>
      )}

      {(mode === 'login' || mode === 'register' || mode === 'forgot') && (
        <form className="card stack" onSubmit={handleSubmit}>
          {mode === 'register' && (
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

          {mode !== 'forgot' && (
            <TextField
              label={mode === 'register' ? 'Пароль (не короче 8 символов)' : 'Пароль'}
              type="password"
              value={password}
              onChange={setPassword}
              autoComplete={mode === 'register' ? 'new-password' : 'current-password'}
              minLength={mode === 'register' ? 8 : undefined}
              maxLength={128}
              required
            />
          )}

          {mode === 'forgot' && (
            <p className="hint">Мы отправим на эту почту код для смены пароля.</p>
          )}

          {error && (
            <p className="alert" role="alert">
              {error}
            </p>
          )}

          <button className="button" type="submit" disabled={pending}>
            {pending
              ? 'Подождите…'
              : mode === 'register'
                ? 'Получить код на почту'
                : mode === 'forgot'
                  ? 'Отправить код'
                  : 'Войти'}
          </button>
        </form>
      )}

      {mode === 'login' && (
        <>
          <button className="button-quiet" type="button" onClick={() => { setNotice(null); setMode('forgot') }}>
            Забыли пароль?
          </button>
          <button className="button-quiet" type="button" onClick={() => { setNotice(null); setMode('register') }}>
            Нет аккаунта? Создать
          </button>
        </>
      )}

      {(mode === 'register' || mode === 'forgot') && (
        <button className="button-quiet" type="button" onClick={() => setMode('login')}>
          Уже есть аккаунт? Войти
        </button>
      )}
    </main>
  )
}

function TelegramButton({ onClick }: { onClick(): Promise<void> }) {
  const { pending, error, run } = useSubmit()

  return (
    <div className="stack">
      <button className="button" type="button" disabled={pending} onClick={() => void run(onClick)}>
        {pending ? 'Входим…' : 'Войти через Telegram'}
      </button>
      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}
    </div>
  )
}
