import { useState } from 'react'
import { useAuth } from '../auth/useAuth'
import { TextField } from '../components/TextField'
import { TopBar } from '../components/TopBar'
import { useI18n } from '../i18n/useI18n'
import { getPendingInvite, getPendingJoin, parseLink, setPendingInvite, setPendingJoin } from '../invite'
import { LoginScreen } from './LoginScreen'
import { ParentHome } from './ParentHome'

/** Что видит человек без входа: расписание. Вход и запись по кнопке. */
export function GuestApp() {
  const { telegramError } = useAuth()
  const { t } = useI18n()
  // Если вход не удался или человек пришёл по приглашению, сразу показываем вход.
  const [view, setView] = useState<'schedule' | 'login'>(telegramError || getPendingInvite() ? 'login' : 'schedule')

  const [pasted, setPasted] = useState('')
  const [slug, setSlug] = useState(getPendingJoin)

  const login = () => setView('login')

  if (view === 'login') {
    return (
      <>
        <TopBar />
        <LoginScreen onBack={() => setView('schedule')} />
      </>
    )
  }

  // Без ссылки учителя показывать нечего: расписание у каждого учителя своё.
  if (!slug) {
    const parsed = parseLink(pasted)

    return (
      <>
        <TopBar onSignIn={login} />
        <main className="screen">
          <header className="stack">
            <h1>{t('guest.title')}</h1>
          </header>

          <section className="card stack">
            <h2>{t('guest.parentTitle')}</h2>
            <p className="hint">{t('guest.parentHint')}</p>
            <TextField
              label={t('guest.linkLabel')}
              value={pasted}
              onChange={setPasted}
              placeholder={t('guest.linkPlaceholder')}
            />
            {pasted.trim() !== '' && parsed === null && <p className="hint">{t('guest.linkInvalid')}</p>}
            <button
              className="button"
              type="button"
              disabled={parsed === null}
              onClick={() => {
                if (!parsed) return

                if (parsed.type === 'invite') {
                  // Личное приглашение принимает вошедший человек: сначала вход.
                  setPendingInvite(parsed.token)
                  setView('login')
                  return
                }

                setPendingJoin(parsed.slug)
                setSlug(parsed.slug)
              }}
            >
              {t('guest.openPage')}
            </button>
          </section>

          <section className="card stack">
            <h2>{t('guest.teacherTitle')}</h2>
            <p className="hint">{t('guest.teacherHint')}</p>
            <button className="button" type="button" onClick={login}>
              {t('guest.teacherButton')}
            </button>
          </section>
        </main>
      </>
    )
  }

  return (
    <>
      <TopBar onSignIn={login} />
      <ParentHome slug={slug} onLogin={login} />
    </>
  )
}
