import { useState, type FormEvent } from 'react'
import { forgotPassword, resendRegistrationCode, resetPassword } from '../api/auth'
import { useAuth } from '../auth/useAuth'
import { CodeForm } from '../components/CodeForm'
import { TextField } from '../components/TextField'
import { useSubmit } from '../hooks/useSubmit'
import { useI18n } from '../i18n/useI18n'
import { getPendingInvite } from '../invite'

type Mode = 'login' | 'register' | 'verify' | 'forgot' | 'reset'

export function LoginScreen({ onBack }: { onBack?: () => void }) {
  const { signInWithEmail, signInWithTelegram, startSignUp, finishSignUp, telegramError, inTelegram } =
    useAuth()
  const { t } = useI18n()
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

  return (
    <main className="screen">
      <header className="stack">
        {onBack && (
          <div className="screen-top">
            <button className="button-quiet" type="button" onClick={onBack}>
              {t('login.toSchedule')}
            </button>
          </div>
        )}
        <h1>{t(`login.title.${mode}`)}</h1>
        {mode === 'login' && (
          <p className="lead">
            {inTelegram ? t('login.leadTelegram') : t('login.leadWeb')}
          </p>
        )}
        {hasInvite && (mode === 'login' || mode === 'register') && (
          <p className="notice">
            {t('login.invited')}
          </p>
        )}
      </header>

      {telegramError && (
        <p className="alert" role="alert">
          {telegramError}
        </p>
      )}

      {notice && <p className="notice">{notice}</p>}

      <p className="hint">
        {t('login.consent')}{' '}
        <a href="/privacy.html" target="_blank" rel="noopener noreferrer">
          {t('login.privacy')}
        </a>
      </p>

      {mode === 'login' && inTelegram && (
        <TelegramButton onClick={signInWithTelegram} />
      )}

      {mode === 'verify' && (
        <CodeForm
          email={email}
          submitLabel={t('login.verifyAndSignIn')}
          onSubmit={(code) => finishSignUp(email, code)}
          onResend={() => resendRegistrationCode(email)}
          onBack={() => setMode('register')}
        />
      )}

      {mode === 'reset' && (
        <CodeForm
          email={email}
          submitLabel={t('login.changePassword')}
          onSubmit={async (code) => {
            await resetPassword(email, code, newPassword)
            setPassword('')
            setNotice(t('login.passwordChanged'))
            setMode('login')
          }}
          onBack={() => setMode('forgot')}
        >
          <TextField
            label={t('login.newPassword')}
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
                label={t('login.firstName')}
                value={firstName}
                onChange={setFirstName}
                autoComplete="given-name"
                maxLength={100}
                required
              />
              <TextField
                label={t('login.lastName')}
                value={lastName}
                onChange={setLastName}
                autoComplete="family-name"
                maxLength={100}
              />
            </>
          )}

          <TextField
            label={t('login.email')}
            type="email"
            value={email}
            onChange={setEmail}
            autoComplete="email"
            inputMode="email"
            required
          />

          {mode !== 'forgot' && (
            <TextField
              label={mode === 'register' ? t('login.passwordNew') : t('login.password')}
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
            <p className="hint">{t('login.forgotHint')}</p>
          )}

          {error && (
            <p className="alert" role="alert">
              {error}
            </p>
          )}

          <button className="button" type="submit" disabled={pending}>
            {pending
              ? t('common.wait')
              : mode === 'register'
                ? t('login.getCode')
                : mode === 'forgot'
                  ? t('login.sendCode')
                  : t('common.signIn')}
          </button>
        </form>
      )}

      {mode === 'login' && (
        <>
          <button className="button-quiet" type="button" onClick={() => { setNotice(null); setMode('forgot') }}>
            {t('login.forgot')}
          </button>
          <button className="button-quiet" type="button" onClick={() => { setNotice(null); setMode('register') }}>
            {t('login.noAccount')}
          </button>
        </>
      )}

      {(mode === 'register' || mode === 'forgot') && (
        <button className="button-quiet" type="button" onClick={() => setMode('login')}>
          {t('login.haveAccount')}
        </button>
      )}
    </main>
  )
}

function TelegramButton({ onClick }: { onClick(): Promise<void> }) {
  const { t } = useI18n()
  const { pending, error, run } = useSubmit()

  return (
    <div className="stack">
      <button className="button" type="button" disabled={pending} onClick={() => void run(onClick)}>
        {pending ? t('login.telegramPending') : t('login.telegram')}
      </button>
      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}
    </div>
  )
}
