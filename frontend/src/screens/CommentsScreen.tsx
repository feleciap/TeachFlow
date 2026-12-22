import { useState } from 'react'
import { getMyStudents } from '../api/people'
import { Thread } from '../components/Thread'
import { useLoad } from '../hooks/useLoad'
import { useI18n } from '../i18n/useI18n'
import { studentName } from '../roles'

/** Родитель: переписка с учителем по каждому ребёнку. */
export function CommentsScreen() {
  const { t } = useI18n()
  const mine = useLoad(getMyStudents, 'mine-comments')
  const [picked, setPicked] = useState<number | null>(null)

  const students = mine.data?.students ?? []
  // Ребёнок один: сразу переписка. Детей несколько: сначала выбор.
  const openId = students.length === 1 ? students[0].id : picked

  return (
    <main className="screen">
      <header className="stack">
        <h1>{t('hub.comments')}</h1>
        <p className="lead">{t('hub.commentsHint')}</p>
      </header>

      {mine.error && (
        <p className="alert" role="alert">
          {mine.error}
        </p>
      )}
      {mine.loading && <p className="hint">{t('common.loading')}</p>}
      {mine.data && students.length === 0 && <p className="hint">{t('hub.noChildren')}</p>}

      {students.length > 1 && (
        <section className="card stack">
          <h2>{t('hub.pickChild')}</h2>
          <div className="row">
            {students.map((student) => (
              <button
                key={student.id}
                type="button"
                className={picked === student.id ? 'button button-small' : 'button-quiet'}
                onClick={() => setPicked(student.id)}
              >
                {studentName(student)}
              </button>
            ))}
          </div>
        </section>
      )}

      {openId !== null && (
        <section className="card stack">
          <Thread studentId={openId} />
        </section>
      )}
    </main>
  )
}
