import { useState, type FormEvent } from 'react'
import { usePersistentState } from '../hooks/usePersistentState'
import {
  approveParentRequest,
  createStudent,
  listParentRequests,
  listStudents,
  rejectParentRequest,
} from '../api/people'
import { TextField } from '../components/TextField'
import { useLoad } from '../hooks/useLoad'
import { StudentPage } from './StudentPage'
import { useSubmit } from '../hooks/useSubmit'
import { studentName } from '../roles'
import type { ParentRequest, Student } from '../types'

const NEW_STUDENT = 'new'

/** Лучший кандидат из списка: ученик, чьё имя начинается так же, как в запросе. */
function guessStudent(request: ParentRequest, students: Student[]): string {
  const first = (request.requested_name ?? '').trim().split(/\s+/)[0]?.toLowerCase()

  if (!first) return NEW_STUDENT

  const match = students.find((student) => student.first_name.toLowerCase() === first)

  return match ? String(match.id) : NEW_STUDENT
}

export function StudentsScreen({ onChanged }: { onChanged?: () => void }) {
  const students = useLoad(listStudents, 'students')
  const requests = useLoad(listParentRequests, 'requests')
  const [openId, setOpenId] = usePersistentState<number | null>('student-open', null, (raw) =>
    raw === null || typeof raw === 'number' ? (raw as number | null) : undefined,
  )
  const [adding, setAdding] = useState(false)

  function reloadAll() {
    students.reload()
    requests.reload()
    onChanged?.()
  }

  if (openId !== null) {
    return <StudentPage studentId={openId} onBack={() => setOpenId(null)} />
  }

  return (
    <main className="screen">
      <header className="stack">
        <h1>Ученики</h1>
        <p className="hint">Нажмите на имя: откроется страница ученика со всем, что его касается.</p>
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

      <section className="stack">
        {students.loading && !students.data && <p className="hint">Загружаем…</p>}
        {students.data?.length === 0 && <p className="hint">Учеников пока нет. Добавьте первого.</p>}
        {students.data?.map((student) => (
          <button className="student-row" type="button" key={student.id} onClick={() => setOpenId(student.id)}>
            <span>{studentName(student)}</span>
            <span className="student-row-arrow" aria-hidden="true">
              ›
            </span>
          </button>
        ))}
      </section>

      {adding ? (
        <>
          <AddStudentForm
            onAdded={() => {
              setAdding(false)
              reloadAll()
            }}
          />
          <button className="button-quiet" type="button" onClick={() => setAdding(false)}>
            Отмена
          </button>
        </>
      ) : (
        <button className="button" type="button" onClick={() => setAdding(true)}>
          + Добавить ученика
        </button>
      )}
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
