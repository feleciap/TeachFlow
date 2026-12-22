import { getPublicWorkspace } from '../api/workspaces'
import { useLoad } from '../hooks/useLoad'
import { useSubmit } from '../hooks/useSubmit'
import { useI18n } from '../i18n/useI18n'
import { clearPendingJoin } from '../invite'
import { useWorkspace } from '../workspace/useWorkspace'

/** Человек пришёл по общей ссылке учителя: показываем, к кому он вступает. */
export function JoinScreen({ slug, onDone }: { slug: string; onDone(): void }) {
  const { t } = useI18n()
  const { join, workspaces } = useWorkspace()
  const { pending, error, run } = useSubmit()
  const info = useLoad(() => getPublicWorkspace(slug), slug)

  function finish() {
    clearPendingJoin()
    onDone()
  }

  const alreadyIn = workspaces.some((item) => item.slug === slug)

  return (
    <main className="screen">
      <header className="stack">
        <h1>{t('join.title')}</h1>
      </header>

      {info.loading && <p className="hint">{t('join.checking')}</p>}

      {info.error && (
        <section className="card stack">
          <p className="alert" role="alert">
            {info.error}
          </p>
          <button className="button" type="button" onClick={finish}>
            {t('common.continue')}
          </button>
        </section>
      )}

      {info.data && (
        <section className="card stack">
          <p>{t('join.invites', { name: info.data.name })}</p>

          {error && (
            <p className="alert" role="alert">
              {error}
            </p>
          )}

          <button
            className="button"
            type="button"
            disabled={pending}
            onClick={() =>
              void run(async () => {
                if (!alreadyIn) await join(slug)

                finish()
              })
            }
          >
            {pending ? t('setup.connecting') : t('common.continue')}
          </button>
          <button className="button-quiet" type="button" onClick={finish}>
            {t('common.notNow')}
          </button>
        </section>
      )}
    </main>
  )
}
