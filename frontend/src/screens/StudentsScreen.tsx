import { useState, type FormEvent } from 'react'
import { usePersistentState } from '../hooks/usePersistentState'
import {
  approveParentRequest,
  archiveStudent,
  createParentInvite,
  createStudent,
  listParentRequests,
  listStudents,
  rejectParentRequest,
  unlinkParent,
} from '../api/people'
import { InviteBox } from '../components/InviteBox'
import { Thread } from '../components/Thread'
import { TextField } from '../components/TextField'
import { useLoad } from '../hooks/useLoad'
import { StudentPage } from './StudentPage'
import { useSubmit } from '../hooks/useSubmit'
import { studentName } from '../roles'
import type { Invite, ParentRequest, Student } from '../types'

const NEW_STUDENT = 'new'

/** Лучший кандидат из списка: ученик, чьё имя начинается так же, как в запросе. */
function guessStudent(request: ParentRequest, students: Student[]): string {
  const first = (request.requested_name ?? '').trim().split(/\s+/)[0]?.toLowerCase()

  if (!first) return NEW_STUDENT

  const match = students.find((student) => student.first_name.toLowerCase() === first)

  return match ? String(match.id) : NEW_STUDENT
}

export function StudentsScreen() {
  const students = useLoad(listStudents, 'students')
  const requests = useLoad(listParentRequests, 'requests')
  const [openId, setOpenId] = usePersistentState<number | null>('student-open', null, (raw) =>
    raw === null || typeof raw === 'number' ? (raw as number | null) : undefined,
  )

  function reloadAll() {
    students.reload()
    requests.reload()
  }

  if (openId !== null) {
    return <StudentPage studentId={openId} onBack={() => setOpenId(null)} />
  }

  return (
    <main className="screen">
      <header className="stack">
        <span className="brand">TeachFlow</span>
        <h1>Ученики</h1>
        <p className="lead">
          Нажмите на ученика: откроются его занятия, оплата, домашка и переписка. Родители приходят по вашей
          ссылке и присылают запрос.
        </p>
      </header>

      {(students.error || requests.error) && (
        <p className="alert" role="alert">
          {students.error ?? requests.error}
        </p>
      )}

      {requests.data && requests.data.length > 0 && (
        <section className="card stack">
          <h2>Запросы родителей ({requests.data.length})</h2>
          {requests.data.map((request) => (
            <RequestCard
              key={request.id}
              request={request}
              students={students.data ?? []}
              onDone={reloadAll}
            />
          ))}
        </section>
      )}

      <AddStudentForm onAdded={reloadAll} />

      <section className="stack">
        <h2>Список</h2>
        {students.loading && <p className="hint">Загружаем…</p>}
        {students.data?.length === 0 && <p className="hint">Учеников пока нет. Добавьте первого выше.</p>}
        {students.data?.map((student) => (
          <StudentCard
            key={student.id}
            student={student}
            onChanged={reloadAll}
            onOpen={() => setOpenId(student.id)}
          />
        ))}
      </section>
    </main>
  )
}

function RequestCard({
  request,
  students,
  onDone,
}: {
  request: ParentRequest
  students: Student[]
  onDone(): void
}) {
  const { pending, error, run } = useSubmit()
  // Пока человек сам не выбрал, подставляем лучшее совпадение по имени (список учеников мог загрузиться позже).
  const [picked, setPicked] = useState<string | null>(null)
  const choice = picked ?? guessStudent(request, students)

  return (
    <article className="booking">
      <p>
        <strong>{request.parent.name}</strong>
        {request.parent.contact && <span className="hint"> · {request.parent.contact}</span>}
      </p>
      <p>
        Говорит, что родитель: <strong>{request.requested_name}</strong>
      </p>

      <div className="field">
        <label className="field-label" htmlFor={`req-${request.id}`}>
          Какой это ученик
        </label>
        <select id={`req-${request.id}`} value={choice} onChange={(event) => setPicked(event.target.value)}>
          <option value={NEW_STUDENT}>Новый ученик «{request.requested_name}»</option>
          {students.map((student) => (
            <option key={student.id} value={student.id}>
              {studentName(student)}
            </option>
          ))}
        </select>
      </div>

      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}

      <div className="booking-actions">
        <button
          className="button button-small"
          type="button"
          disabled={pending}
          onClick={() =>
            void run(async () => {
              await approveParentRequest(request.id, choice === NEW_STUDENT ? null : Number(choice))
              onDone()
            })
          }
        >
          Подтвердить
        </button>
        <button
          className="button-quiet"
          type="button"
          disabled={pending}
          onClick={() =>
            void run(async () => {
              await rejectParentRequest(request.id)
              onDone()
            })
          }
        >
          Отклонить
        </button>
      </div>
    </article>
  )
}

function AddStudentForm({ onAdded }: { onAdded(): void }) {
  const { pending, error, run } = useSubmit()
  const [firstName, setFirstName] = useState('')
  const [lastName, setLastName] = useState('')

  function handleSubmit(event: FormEvent) {
    event.preventDefault()

    void run(async () => {
      await createStudent({ first_name: firstName.trim(), last_name: lastName.trim() || undefined })
      setFirstName('')
      setLastName('')
      onAdded()
    })
  }

  return (
    <form className="card stack" onSubmit={handleSubmit}>
      <h2>Новый ученик</h2>
      <TextField label="Имя" value={firstName} onChange={setFirstName} maxLength={100} required />
      <TextField label="Фамилия (необязательно)" value={lastName} onChange={setLastName} maxLength={100} />

      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}

      <button className="button" type="submit" disabled={pending}>
        {pending ? 'Добавляем…' : 'Добавить'}
      </button>
    </form>
  )
}

function StudentCard({
  student,
  onChanged,
  onOpen,
}: {
  student: Student
  onChanged(): void
  onOpen(): void
}) {
  const { pending, error, run } = useSubmit()
  const [invite, setInvite] = useState<Invite | null>(null)
  const [confirmArchive, setConfirmArchive] = useState(false)
  const [chat, setChat] = useState(false)

  return (
    <article className="card stack">
      <div className="row row-between">
        <h3>
          <button className="student-link" type="button" onClick={onOpen}>
            {studentName(student)}
          </button>
        </h3>
        <button className="button button-small" type="button" onClick={onOpen}>
          Открыть
        </button>
      </div>

      {student.parents.length === 0 ? (
        <p className="hint">Родители пока не привязаны.</p>
      ) : (
        student.parents.map((parent) => (
          <div className="row row-between" key={parent.link_id}>
            <div className="child-info">
              <span>{parent.name}</span>
              {parent.contact && <span className="hint">{parent.contact}</span>}
            </div>
            <button
              className="button-quiet"
              type="button"
              disabled={pending}
              onClick={() =>
                void run(async () => {
                  await unlinkParent(student.id, parent.link_id)
                  onChanged()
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

      {invite && <InviteBox invite={invite} />}

      {chat && <Thread studentId={student.id} />}

      <div className="booking-actions">
        <button className="button-quiet" type="button" onClick={() => setChat((value) => !value)}>
          {chat ? 'Скрыть переписку' : 'Переписка с родителями'}
        </button>
        {!invite && (
          <button
            className="button button-small"
            type="button"
            disabled={pending}
            onClick={() => void run(async () => setInvite(await createParentInvite(student.id)))}
          >
            Пригласить родителя
          </button>
        )}

        {confirmArchive ? (
          <button
            className="button-danger"
            type="button"
            disabled={pending}
            onClick={() =>
              void run(async () => {
                await archiveStudent(student.id)
                onChanged()
              })
            }
          >
            Точно убрать в архив
          </button>
        ) : (
          <button className="button-quiet" type="button" onClick={() => setConfirmArchive(true)}>
            В архив
          </button>
        )}
      </div>
    </article>
  )
}
