import { useState, type FormEvent } from 'react'
import { getOnline, saveOnline, saveStudentOnline } from '../api/materials'
import { useLoad } from '../hooks/useLoad'
import { useSubmit } from '../hooks/useSubmit'
import { TextField } from './TextField'

/** Учитель: общая ссылка на видеозвонок и доску, а для отдельного ученика можно задать свои. */
export function OnlineSettings() {
  const online = useLoad(getOnline, 'online-settings')
  const data = online.data

  return (
    <section className="card stack">
      <h2>Онлайн-занятия</h2>
      <p className="hint">
        Вставьте ссылку на комнату в Zoom, Телемост, Google Meet и ссылку на онлайн-доску (Miro, Excalidraw
        или встроенную доску звонка). Родители увидят кнопки «Войти на занятие» и «Открыть доску».
      </p>

      {online.error && (
        <p className="alert" role="alert">
          {online.error}
        </p>
      )}

      {data && (
        <>
          <LinksForm
            key={`ws-${data.online_link}-${data.board_link}`}
            title="Для всех учеников"
            online={data.online_link ?? ''}
            board={data.board_link ?? ''}
            onSave={async (values) => {
              await saveOnline(values)
              online.reload()
            }}
          />

          {data.students.length > 0 && <h3>Свои ссылки ученика</h3>}
          {data.students.map((student) => (
            <StudentLinks
              key={`${student.student_id}-${student.online_link}-${student.board_link}`}
              name={student.name}
              online={student.online_link ?? ''}
              board={student.board_link ?? ''}
              onSave={async (values) => {
                await saveStudentOnline(student.student_id, values)
                online.reload()
              }}
            />
          ))}
        </>
      )}
    </section>
  )
}

function StudentLinks(props: {
  name: string
  online: string
  board: string
  onSave(values: { online_link: string; board_link: string }): Promise<void>
}) {
  const [open, setOpen] = useState(false)
  const has = props.online !== '' || props.board !== ''

  return (
    <div className="stack">
      <button className="button-quiet" type="button" onClick={() => setOpen(!open)}>
        {props.name}
        {has ? ' · свои ссылки заданы' : ''}
      </button>
      {open && (
        <LinksForm
          title={`Ссылки для ${props.name}`}
          online={props.online}
          board={props.board}
          onSave={props.onSave}
        />
      )}
    </div>
  )
}

function LinksForm({
  title,
  online,
  board,
  onSave,
}: {
  title: string
  online: string
  board: string
  onSave(values: { online_link: string; board_link: string }): Promise<void>
}) {
  const { pending, error, run } = useSubmit()
  const [call, setCall] = useState(online)
  const [boardLink, setBoardLink] = useState(board)
  const [saved, setSaved] = useState(false)

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setSaved(false)

    void run(async () => {
      await onSave({ online_link: call.trim(), board_link: boardLink.trim() })
      setSaved(true)
    })
  }

  return (
    <form className="stack" onSubmit={handleSubmit}>
      <strong>{title}</strong>
      <TextField label="Ссылка на видеозвонок (https://…)" type="url" value={call} onChange={setCall} maxLength={500} />
      <TextField label="Ссылка на доску (https://…)" type="url" value={boardLink} onChange={setBoardLink} maxLength={500} />

      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}
      {saved && <p className="done-mark">✓ Сохранено</p>}

      <button className="button button-small" type="submit" disabled={pending}>
        {pending ? 'Сохраняем…' : 'Сохранить'}
      </button>
    </form>
  )
}
