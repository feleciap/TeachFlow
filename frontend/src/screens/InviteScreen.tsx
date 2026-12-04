import { useState } from 'react'
import { acceptInvite, previewInvite } from '../api/people'
import { useAuth } from '../auth/useAuth'
import { useLoad } from '../hooks/useLoad'
import { useSubmit } from '../hooks/useSubmit'
import { clearPendingInvite } from '../invite'

/** Показывается вошедшему человеку, который пришёл по ссылке-приглашению. */
export function InviteScreen({ token, onDone }: { token: string; onDone(): void }) {
  const { user, refreshUser } = useAuth()
  const { pending, error, run } = useSubmit()
  const preview = useLoad(() => previewInvite(token), token)
  const [accepted, setAccepted] = useState<string | null>(null)

  function finish() {
    clearPendingInvite()
    // Приглашение помощника меняет роль, поэтому профиль перечитываем.
    void refreshUser().finally(onDone)
  }

  const kind = preview.data?.kind

  // Родителю приглашение помощника не подходит, и наоборот: сотрудник не станет родителем ребёнка.
  const wrongRole = kind === 'parent' && user?.role !== 'parent'

  return (
    <main className="screen">
      <header className="stack">
        <span className="brand">TeachFlow</span>
        <h1>Приглашение</h1>
      </header>

      {preview.loading && <p className="hint">Проверяем приглашение…</p>}

      {preview.error && (
        <section className="card stack">
          <p className="alert" role="alert">
            {preview.error}
          </p>
          <button className="button" type="button" onClick={finish}>
            Продолжить
          </button>
        </section>
      )}

      {accepted && (
        <section className="card stack">
          <p>{accepted}</p>
          <button className="button" type="button" onClick={finish}>
            Продолжить
          </button>
        </section>
      )}

      {preview.data && !accepted && (
        <section className="card stack">
          {kind === 'assistant' ? (
            <p>Вас приглашают стать помощником учителя. Вы сможете вести расписание и учеников.</p>
          ) : (
            <p>
              Вас приглашают как родителя ученика <strong>{preview.data.student_name}</strong>. После
              принятия вы сможете записывать ребёнка на занятия.
            </p>
          )}

          {wrongRole && (
            <p className="alert" role="alert">
              Это приглашение для родителей. Откройте его в аккаунте родителя.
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
            disabled={pending || wrongRole}
            onClick={() =>
              void run(async () => {
                const result = await acceptInvite(token)

                setAccepted(
                  result.kind === 'assistant'
                    ? 'Готово: вы теперь помощник учителя.'
                    : `Готово: ${result.student?.first_name ?? 'ребёнок'} привязан к вашему аккаунту.`,
                )
              })
            }
          >
            {pending ? 'Принимаем…' : 'Принять приглашение'}
          </button>
          <button className="button-quiet" type="button" onClick={finish}>
            Не сейчас
          </button>
        </section>
      )}
    </main>
  )
}
