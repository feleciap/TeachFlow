import { getOnline } from '../api/materials'
import { useLoad } from '../hooks/useLoad'
import { useI18n } from '../i18n/useI18n'

function Buttons({ call, board }: { call: string | null; board: string | null }) {
  const { t } = useI18n()

  return (
    <div className="stack">
      {call && (
        <a className="button" href={call} target="_blank" rel="noopener noreferrer nofollow">
          {t('online.call')}
        </a>
      )}
      {board && (
        <a className="button-quiet" href={board} target="_blank" rel="noopener noreferrer nofollow">
          {t('online.board')}
        </a>
      )}
    </div>
  )
}

/** Родитель: кнопки «Войти на занятие» и «Открыть доску». Если у ребёнка свои ссылки, показываются они. */
export function OnlineScreen() {
  const { t } = useI18n()
  const online = useLoad(getOnline, 'online-parent')
  const data = online.data

  const own = (data?.students ?? []).filter((s) => s.online_link || s.board_link)
  const hasAny = Boolean(data?.online_link || data?.board_link || own.length > 0)

  return (
    <main className="screen">
      <header className="stack">
        <h1>{t('online.title')}</h1>
      </header>

      {online.error && (
        <p className="alert" role="alert">
          {online.error}
        </p>
      )}

      {data && !hasAny && <p className="hint">{t('online.none')}</p>}

      {data && (data.online_link || data.board_link) && (
        <section className="card stack">
          <Buttons call={data.online_link} board={data.board_link} />
        </section>
      )}

      {own.map((student) => (
        <section className="card stack" key={student.student_id}>
          <strong>{t('online.forChild', { name: student.name })}</strong>
          <Buttons call={student.online_link ?? data?.online_link ?? null} board={student.board_link ?? data?.board_link ?? null} />
        </section>
      ))}
    </main>
  )
}
