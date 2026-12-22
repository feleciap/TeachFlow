import { useEffect, useState, type FormEvent } from 'react'
import { deleteMessage, getMessages, sendMessage } from '../api/learning'
import { useWorkspace } from '../workspace/useWorkspace'
import { formatUtcDateTime } from '../dates'
import { useLoad } from '../hooks/useLoad'
import { useSubmit } from '../hooks/useSubmit'
import { roleLabel } from '../roles'
import { TextArea } from './TextArea'

const REFRESH_MS = 20_000

/** Переписка учителя и родителей по одному ученику. Все участники видят всю историю. */
export function Thread({ studentId }: { studentId: number }) {
  const { isOwner } = useWorkspace()
  const messages = useLoad(() => getMessages(studentId), String(studentId))
  const send = useSubmit()
  const remove = useSubmit()
  const [text, setText] = useState('')
  const reload = messages.reload

  // Пока переписка открыта, раз в 20 секунд проверяем новые сообщения.
  useEffect(() => {
    const timer = window.setInterval(reload, REFRESH_MS)

    return () => window.clearInterval(timer)
  }, [reload])

  function handleSubmit(event: FormEvent) {
    event.preventDefault()

    void send.run(async () => {
      await sendMessage(studentId, text.trim())
      setText('')
      reload()
    })
  }

  return (
    <div className="stack">
      {messages.error && (
        <p className="alert" role="alert">
          {messages.error}
        </p>
      )}

      {messages.loading && <p className="hint">Загружаем…</p>}

      {messages.data?.length === 0 && (
        <p className="hint">Сообщений пока нет. Напишите первым.</p>
      )}

      <div className="thread" aria-live="polite">
        {messages.data?.map((message) => (
          <article className={`message${message.mine ? ' is-mine' : ''}`} key={message.id}>
            <div className="message-meta">
              <span>
                {message.mine ? 'Вы' : message.author_name}
                {message.author_role !== 'parent' ? ` (${roleLabel(message.author_role)})` : ''}
              </span>
              <span>{formatUtcDateTime(message.created_at)}</span>
            </div>
            <p>{message.text}</p>
            {(message.mine || isOwner) && (
              <button
                className="button-quiet"
                type="button"
                disabled={remove.pending}
                onClick={() =>
                  void remove.run(async () => {
                    await deleteMessage(message.id)
                    reload()
                  })
                }
              >
                Удалить
              </button>
            )}
          </article>
        ))}
      </div>

      {remove.error && (
        <p className="alert" role="alert">
          {remove.error}
        </p>
      )}

      <form className="stack" onSubmit={handleSubmit}>
        <TextArea
          label="Сообщение"
          value={text}
          onChange={setText}
          maxLength={2000}
          placeholder="Например: сегодня Маша хорошо работала на уроке"
          required
        />

        {send.error && (
          <p className="alert" role="alert">
            {send.error}
          </p>
        )}

        <button className="button" type="submit" disabled={send.pending || text.trim() === ''}>
          {send.pending ? 'Отправляем…' : 'Отправить'}
        </button>
      </form>
    </div>
  )
}
