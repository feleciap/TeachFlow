import { useState } from 'react'
import { createAssistantInvite, listTeam, removeAssistant } from '../api/people'
import { useLoad } from '../hooks/useLoad'
import { useSubmit } from '../hooks/useSubmit'
import { roleLabel } from '../roles'
import type { Invite } from '../types'
import { InviteBox } from './InviteBox'

/** Команда: видит и меняет только учитель. */
export function TeamSection() {
  const team = useLoad(listTeam, 'team')
  const action = useSubmit()
  const [invite, setInvite] = useState<Invite | null>(null)
  const [confirmId, setConfirmId] = useState<number | null>(null)

  return (
    <section className="card stack">
      <h2>Команда</h2>

      {team.error && (
        <p className="alert" role="alert">
          {team.error}
        </p>
      )}

      {team.data?.map((member) => (
        <div className="row row-between" key={member.id}>
          <div className="child-info">
            <strong>{member.name}</strong>
            <span className="hint">
              {roleLabel(member.role)}
              {member.contact ? ` · ${member.contact}` : ''}
            </span>
          </div>

          {member.role === 'assistant' &&
            (confirmId === member.id ? (
              <button
                className="button-danger"
                type="button"
                disabled={action.pending}
                onClick={() =>
                  void action.run(async () => {
                    await removeAssistant(member.id)
                    setConfirmId(null)
                    team.reload()
                  })
                }
              >
                Точно убрать
              </button>
            ) : (
              <button className="button-quiet" type="button" onClick={() => setConfirmId(member.id)}>
                Убрать
              </button>
            ))}
        </div>
      ))}

      {action.error && (
        <p className="alert" role="alert">
          {action.error}
        </p>
      )}

      {invite ? (
        <InviteBox invite={invite} />
      ) : (
        <button
          className="button"
          type="button"
          disabled={action.pending}
          onClick={() => void action.run(async () => setInvite(await createAssistantInvite()))}
        >
          Пригласить помощника
        </button>
      )}
    </section>
  )
}
