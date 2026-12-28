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
          {t('home.youAre', { role: roleLabel(role).toLowerCase() })}
        </p>
      </header>

      <WorkspaceSection />

      {isStaff && <JoinLinks />}
      {isStaff && <OnlineSettings />}

      {isOwner && <StorefrontForm key={current.id} />}

      {isOwner && <TeamSection />}

      <EmailAccess />

    </main>
  )
}
