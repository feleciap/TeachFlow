import { useState } from 'react'
import { useAuth } from '../auth/useAuth'
import { CONTACTS } from '../contacts'
import { useI18n } from '../i18n/useI18n'

function SignInIcon() {
  return (
    <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M14 4h4a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-4" />
      <path d="M10 8l4 4-4 4" />
      <path d="M14 12H4" />
    </svg>
  )
}

function SignOutIcon() {
  return (
    <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M10 4H6a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h4" />
      <path d="M16 8l4 4-4 4" />
      <path d="M20 12H10" />
    </svg>
  )
}

function HelpIcon() {
  return (
    <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <circle cx="12" cy="12" r="9" />
      <path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.7.3-1 .9-1 1.7" />
      <path d="M12 17h.01" />
    </svg>
  )
}

function GlobeIcon() {
  return (
    <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <circle cx="12" cy="12" r="9" />
      <path d="M3 12h18" />
      <path d="M12 3a14 14 0 0 1 0 18a14 14 0 0 1 0-18" />
    </svg>
  )
}

/**
 * Верхняя панель: название, смена языка и вход или выход в правом углу.
 * onSignIn: для гостя; пока его нет, кнопки входа нет (например, уже открыт экран входа).
 */
export function TopBar({ onSignIn }: { onSignIn?: () => void }) {
  const { user, signOut } = useAuth()
  const { lang, setLang, t } = useI18n()
  const [contactsOpen, setContactsOpen] = useState(false)

  const hasContacts = Boolean(CONTACTS.phone || CONTACTS.telegram || CONTACTS.email)

  return (
    <header className="topbar">
      <span className="topbar-brand">
        <span className="topbar-mark" aria-hidden="true">
          T
        </span>
        TeachFlow
      </span>

      <div className="topbar-actions">
        <button
          className="topbar-lang"
          type="button"
          aria-label={t('top.language')}
          title={t('top.language')}
          onClick={() => setLang(lang === 'ru' ? 'en' : 'ru')}
        >
          <GlobeIcon />
          <span>{lang === 'ru' ? 'RU' : 'EN'}</span>
        </button>

        <button
          className="topbar-icon"
          type="button"
          aria-label={t('top.contacts')}
          aria-expanded={contactsOpen}
          title={t('top.contacts')}
          onClick={() => setContactsOpen(!contactsOpen)}
        >
          <HelpIcon />
        </button>

        {user ? (
          <button
            className="topbar-icon"
            type="button"
            aria-label={t('top.signOut')}
            title={t('top.signOut')}
            onClick={() => void signOut()}
          >
            <SignOutIcon />
          </button>
        ) : (
          onSignIn && (
            <button
              className="topbar-icon"
              type="button"
              aria-label={t('top.signIn')}
              title={t('top.signIn')}
              onClick={onSignIn}
            >
              <SignInIcon />
            </button>
          )
        )}
      </div>
    
      {contactsOpen && (
        <div className="contacts-panel" role="dialog" aria-label={t('contacts.title')}>
          <strong>{t('contacts.title')}</strong>
          {hasContacts ? <p className="hint">{t('contacts.text')}</p> : <p className="hint">{t('contacts.empty')}</p>}

          {CONTACTS.phone && (
            <a href={`tel:${CONTACTS.phone.replace(/[^+\d]/g, '')}`}>{CONTACTS.phone}</a>
          )}
          {CONTACTS.telegram && (
            <a href={`https://t.me/${CONTACTS.telegram}`} target="_blank" rel="noopener noreferrer">
              Telegram: @{CONTACTS.telegram}
            </a>
          )}
          {CONTACTS.email && <a href={`mailto:${CONTACTS.email}`}>{CONTACTS.email}</a>}

          <button className="button-quiet" type="button" onClick={() => setContactsOpen(false)}>
            {t('contacts.close')}
          </button>
        </div>
      )}
    </header>
  )
}
