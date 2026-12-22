import { formatShortDay } from '../dates'
import { useI18n } from '../i18n/useI18n'
import { roleLabel } from '../roles'
import { useWorkspace } from '../workspace/useWorkspace'

/** Переключатель между учителями и статус пробного периода. */
export function WorkspaceSection() {
  const { workspaces, current, select, isStaff } = useWorkspace()
  const { t } = useI18n()

  if (!current) return null

  const trialEnd = current.trial_ends_at ? formatShortDay(current.trial_ends_at.slice(0, 10)) : null

  return (
    <>
      {isStaff && current.plan === 'trial' && trialEnd && (
        <section className="card stack">
          <h2>{t('workspace.trial')}</h2>
          <p>{t('workspace.trialUntil', { date: trialEnd })}</p>
        </section>
      )}

      {isStaff && current.plan === 'expired' && (
        <section className="card stack">
          <h2>{t('workspace.expired')}</h2>
          <p className="hint">{t('workspace.expiredHint')}</p>
        </section>
      )}

      {workspaces.length > 1 && (
        <section className="card stack">
          <h2>{t('workspace.mine')}</h2>
          {workspaces.map((item) => (
            <div className="row row-between" key={item.id}>
              <div className="child-info">
                <strong>{item.name}</strong>
                <span className="hint">{roleLabel(item.role)}</span>
              </div>
              <button
                className="button-quiet"
                type="button"
                disabled={item.id === current.id}
                onClick={() => select(item.id)}
              >
                {item.id === current.id ? t('workspace.selected') : t('workspace.open')}
              </button>
            </div>
          ))}
        </section>
      )}
    </>
  )
}
