import { useState } from 'react'
import { archiveStudent, createParentInvite, listStudents, unlinkParent } from '../api/people'
import { useLoad } from '../hooks/useLoad'
import { useSubmit } from '../hooks/useSubmit'
import type { Invite } from '../types'
import { InviteBox } from './InviteBox'

/** Для учителя на странице ученика: кто из родителей привязан, приглашение родителя, архив. */
export function StudentManage({ studentId, onArchived }: { studentId: number; onArchived(): void }) {
  const students = useLoad(listStudents, 'students')
  const { pending, error, run } = useSubmit()
  const [invite, setInvite] = useState<Invite | null>(null)
  const [inviteFor, setInviteFor] = useState<'parent' | 'child'>('parent')
  const [confirmArchive, setConfirmArchive] = useState(false)

  const student = students.data?.find((item) => item.id === studentId)

  if (!student) return null

  return (
    <section className="card stack">
      <h2>Родители и ученик</h2>

      {student.parents.length === 0 ? (
        <p className="hint">Пока никто не привязан. Пригласите родителя или самого ученика.</p>
      ) : (
        student.parents.map((parent) => (
          <div className="row row-between" key={parent.link_id}>
            <div className="child-info">
              <span>
                {parent.name}
                {parent.relation === 'child' && ' (ученик)'}
              </span>
              {parent.contact && <span className="hint">{parent.contact}</span>}
            </div>
            <button
              className="button-quiet"
              type="button"
              disabled={pending}
              onClick={() =>
                void run(async () => {
                  await unlinkParent(student.id, parent.link_id)
                  students.reload()
                })
              }
            >
              Отвязать
            </button>
          </div>
        ))
      )}

      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}

      {invite && (
        <>
          <p className="hint">
            {inviteFor === 'child'
              ? 'Ссылка для самого ученика: он увидит расписание, домашние задания и материалы, но не оплату.'
              : 'Ссылка для родителя: полный доступ, включая запись на занятия и оплату.'}
          </p>
          <InviteBox invite={invite} />
          <button className="button-quiet" type="button" onClick={() => setInvite(null)}>
            Готово
          </button>
        </>
      )}

      {!invite && (
        <div className="stack">
          <button
            className="button"
            type="button"
            disabled={pending}
            onClick={() =>
              void run(async () => {
                setInviteFor('parent')
                setInvite(await createParentInvite(student.id, 'parent'))
              })
            }
          >
            Пригласить родителя
          </button>
          <button
            className="button-quiet"
            type="button"
            disabled={pending}
            onClick={() =>
              void run(async () => {
                setInviteFor('child')
                setInvite(await createParentInvite(student.id, 'child'))
              })
            }
          >
            Пригласить ученика (ребёнка)
          </button>
        </div>
      )}

      {confirmArchive ? (
        <button
          className="button-danger"
          type="button"
          disabled={pending}
          onClick={() =>
            void run(async () => {
              await archiveStudent(student.id)
              onArchived()
            })
          }
        >
          Точно убрать в архив
        </button>
      ) : (
        <button className="button-quiet" type="button" onClick={() => setConfirmArchive(true)}>
          Убрать ученика в архив
        </button>
      )}
    </section>
  )
}
