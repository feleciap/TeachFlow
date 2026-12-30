import { useState } from 'react'
import { acceptInvite, previewInvite } from '../api/people'
import { useWorkspace } from '../workspace/useWorkspace'
import { useLoad } from '../hooks/useLoad'
import { useSubmit } from '../hooks/useSubmit'
import { useI18n } from '../i18n/useI18n'
import { clearPendingInvite } from '../invite'

/** Показывается вошедшему человеку, который пришёл по ссылке-приглашению. */
export function InviteScreen({ token, onDone }: { token: string; onDone(): void }) {
  const { t } = useI18n()
  const { reload } = useWorkspace()
  const { pending, error, run } = useSubmit()
  const preview = useLoad(() => previewInvite(token), token)
  const [accepted, setAccepted] = useState<{ message: string; workspaceId: number } | null>(null)

  function finish() {
    clearPendingInvite()
    // Принятое приглашение добавляет пространство: список перечитываем и сразу открываем его.
    void reload(accepted?.workspaceId).finally(onDone)
  }

  const kind = preview.data?.kind

  return (
    <main className="screen">
      <header className="stack">
        <h1>{t('invite.title')}</h1>
      </header>

      {preview.loading && <p className="hint">{t('invite.checking')}</p>}

      {preview.error && (
        <section className="card stack">
          <p className="alert" role="alert">
            {preview.error}
          </p>
          <button className="button" type="button" onClick={finish}>
            {t('common.continue')}
          </button>
        </section>
      )}

      {accepted && (
        <section className="card stack">
          <p>{accepted.message}</p>
          <button className="button" type="button" onClick={finish}>
            {t('common.continue')}
          </button>
        </section>
      )}

      {preview.data && !accepted && (
        <section className="card stack">
          {kind === 'assistant' ? (
            <p>{t('invite.assistant', { name: preview.data.workspace_name })}</p>
          ) : preview.data.relation === 'child' ? (
            <p>
              {t('invite.studentSelf', {
                name: preview.data.workspace_name,
                student: preview.data.student_name ?? '',
              })}
            </p>
          ) : (
            <p>
              {t('invite.parent', {
                name: preview.data.workspace_name,
                student: preview.data.student_name ?? '',
              })}
            </p>
          )}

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
                const result = await acceptInvite(token)

                setAccepted({
                  workspaceId: result.workspace.id,
                  message:
                    result.kind === 'assistant'
                      ? t('invite.doneAssistant', { name: result.workspace.name })
                      : preview.data?.relation === 'child'
                        ? t('invite.doneStudent', { student: result.student?.first_name ?? t('invite.child') })
                        : t('invite.doneParent', { student: result.student?.first_name ?? t('invite.child') }),
                })
              })
            }
          >
            {pending ? t('invite.accepting') : t('invite.accept')}
          </button>
          <button className="button-quiet" type="button" onClick={finish}>
            {t('common.notNow')}
          </button>
        </section>
      )}
    </main>
  )
}
