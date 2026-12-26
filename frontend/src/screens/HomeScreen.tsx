import { useAuth } from '../auth/useAuth'
import { useI18n } from '../i18n/useI18n'
import { EmailAccess } from '../components/EmailAccess'
import { JoinLinks } from '../components/JoinLinks'
import { OnlineSettings } from '../components/OnlineSettings'
import { StorefrontForm } from '../components/StorefrontForm'
import { TeamSection } from '../components/TeamSection'
import { WorkspaceSection } from '../components/WorkspaceSection'
import { roleLabel } from '../roles'
import { useWorkspace } from '../workspace/useWorkspace'

// Разделы, которые ещё в разработке.
const COMING = ['home.soon.reviews', 'home.soon.telegram'] as const

export function HomeScreen() {
  const { user } = useAuth()
  const { t } = useI18n()
  const { current, role, isStaff, isOwner } = useWorkspace()

  if (!user || !current || !role) return null

  const displayName = user.first_name ?? user.username ?? t('home.friend')

  return (
    <main className="screen">
      <header className="stack">
        <h1>{t('home.hello', { name: displayName })}</h1>
        <p className="hint">{current.name}</p>
        <p className="role-chip" data-role={role}>
          {roleLabel(role)}
        </p>
      </header>

      <WorkspaceSection />

      {isStaff && <JoinLinks />}
      {isStaff && <OnlineSettings />}

      {isOwner && <StorefrontForm key={current.id} />}

      {isOwner && <TeamSection />}

      <EmailAccess />

      <section className="card stack">
        <h2>{t('home.soon')}</h2>
        <ul className="section-list">
          {COMING.map((key) => (
            <li key={key}>
              <span>{t(key)}</span>
              <span className="tag">{t('home.soonTag')}</span>
            </li>
          ))}
        </ul>
      </section>

    </main>
  )
}
