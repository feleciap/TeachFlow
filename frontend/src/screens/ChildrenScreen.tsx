import { useState, type FormEvent } from 'react'
import { cancelRequest, getMyStudents, requestLink } from '../api/people'
import { TextField } from '../components/TextField'
import { Thread } from '../components/Thread'
import { useLoad } from '../hooks/useLoad'
import { StudentPage } from './StudentPage'
import { useSubmit } from '../hooks/useSubmit'
import { studentName } from '../roles'
import { Brand } from '../components/Logo'

/** Родитель: привязанные дети и запрос «я родитель такого-то ученика». */
export function ChildrenScreen() {
  const mine = useLoad(getMyStudents, 'mine')
  const [name, setName] = useState('')
  const [openChat, setOpenChat] = useState<number | null>(null)
  const [openId, setOpenId] = useState<number | null>(null)
  const add = useSubmit()
  const remove = useSubmit()

  function handleSubmit(event: FormEvent) {
    event.preventDefault()

    void add.run(async () => {
      await requestLink(name.trim())
      setName('')
      mine.reload()
    })
  }

  const students = mine.data?.students ?? []
  const requests = mine.data?.requests ?? []

  if (openId !== null) {
    return <StudentPage studentId={openId} onBack={() => setOpenId(null)} />
  }

  return (
    <main className="screen">
      <header className="stack">
        <Brand size={26} />
        <h1>Дети</h1>
        <p className="lead">
          Учитель сам заводит учеников. Напишите, чей вы родитель, и учитель подтвердит связь.
        </p>
      </header>

      {mine.error && (
        <p className="alert" role="alert">
          {mine.error}
        </p>
      )}

      {mine.loading && <p className="hint">Загружаем…</p>}

      {students.length > 0 && (
        <section className="card stack">
          <h2>Ваши дети</h2>
          {students.map((student) => (
            <div className="stack" key={student.id}>
              <div className="row row-between">
                <strong>{studentName(student)}</strong>
                <button
                  className="button button-small"
                  type="button"
                  onClick={() => setOpenId(student.id)}
                >
                  Страница ребёнка
                </button>
                <button
                  className="button-quiet"
                  type="button"
                  onClick={() => setOpenChat(openChat === student.id ? null : student.id)}
                >
                  {openChat === student.id ? 'Скрыть переписку' : 'Написать учителю'}
                </button>
              </div>
              {openChat === student.id && <Thread studentId={student.id} />}
            </div>
          ))}
        </section>
      )}

      {requests.length > 0 && (
        <section className="card stack">
          <h2>Запросы</h2>
          {requests.map((request) => (
            <div className="row row-between" key={request.id}>
              <div className="child-info">
                <strong>{request.requested_name}</strong>
                <span className="hint">
                  {request.status === 'pending' ? 'Ждёт подтверждения учителя' : 'Учитель отклонил запрос'}
                </span>
              </div>
              <button
                className="button-quiet"
                type="button"
                disabled={remove.pending}
                onClick={() =>
                  void remove.run(async () => {
                    await cancelRequest(request.id)
                    mine.reload()
                  })
                }
              >
                {request.status === 'pending' ? 'Отозвать' : 'Убрать'}
              </button>
            </div>
          ))}
          {remove.error && (
            <p className="alert" role="alert">
              {remove.error}
            </p>
          )}
        </section>
      )}

      <form className="card stack" onSubmit={handleSubmit}>
        <h2>Я родитель ученика</h2>
        <TextField
          label="Имя и фамилия ребёнка"
          value={name}
          onChange={setName}
          maxLength={200}
          required
        />
        <p className="hint">
          Если учитель прислал вам ссылку-приглашение, запрос не нужен: откройте ссылку, и ребёнок
          привяжется сразу.
        </p>

        {add.error && (
          <p className="alert" role="alert">
            {add.error}
          </p>
        )}

        <button className="button" type="submit" disabled={add.pending || name.trim() === ''}>
          {add.pending ? 'Отправляем…' : 'Отправить запрос учителю'}
        </button>
      </form>
    </main>
  )
}
