import { useEffect, useState, type FormEvent } from 'react'
import { createChild, deleteChild, listChildren } from '../api/children'
import { errorMessage } from '../api/client'
import { TextField } from '../components/TextField'
import { useSubmit } from '../hooks/useSubmit'
import type { Child } from '../types'

export function ChildrenScreen() {
  const [kids, setKids] = useState<Child[] | null>(null)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [confirmId, setConfirmId] = useState<number | null>(null)

  const [firstName, setFirstName] = useState('')
  const [birthYear, setBirthYear] = useState('')
  const [note, setNote] = useState('')

  const add = useSubmit()
  const remove = useSubmit()

  useEffect(() => {
    let cancelled = false

    listChildren()
      .then((items) => {
        if (!cancelled) setKids(items)
      })
      .catch((error: unknown) => {
        if (!cancelled) setLoadError(errorMessage(error))
      })

    return () => {
      cancelled = true
    }
  }, [])

  function handleAdd(event: FormEvent) {
    event.preventDefault()

    void add.run(async () => {
      const created = await createChild({
        first_name: firstName.trim(),
        birth_year: birthYear ? Number(birthYear) : undefined,
        note: note.trim() || undefined,
      })

      setKids((current) => [...(current ?? []), created])
      setFirstName('')
      setBirthYear('')
      setNote('')
    })
  }

  function handleDelete(id: number) {
    void remove.run(async () => {
      await deleteChild(id)

      setKids((current) => (current ?? []).filter((kid) => kid.id !== id))
      setConfirmId(null)
    })
  }

  return (
    <main className="screen">
      <header className="stack">
        <span className="brand">TeachFlow</span>
        <h1>Дети</h1>
        <p className="lead">
          Профиль ребёнка ведёте вы, отдельный аккаунт ему не нужен. На профиль записываются
          занятия, а учитель видит имя ребёнка и ваши контакты.
        </p>
      </header>

      {loadError && (
        <p className="alert" role="alert">
          {loadError}
        </p>
      )}

      <section className="card stack">
        <h2>Ваши дети</h2>

        {kids === null && !loadError && <p className="hint">Загружаем…</p>}
        {kids?.length === 0 && <p className="hint">Пока никого нет. Добавьте ребёнка ниже.</p>}

        <ul className="section-list">
          {kids?.map((kid) => (
            <li key={kid.id}>
              <span className="child-info">
                <strong>{kid.first_name}</strong>
                {kid.birth_year && <span className="hint"> · {kid.birth_year} г. р.</span>}
                {kid.note && <span className="hint child-note">{kid.note}</span>}
              </span>

              {confirmId === kid.id ? (
                <span className="child-actions">
                  <button
                    className="button-quiet button-danger"
                    type="button"
                    disabled={remove.pending}
                    onClick={() => handleDelete(kid.id)}
                  >
                    Удалить
                  </button>
                  <button className="button-quiet" type="button" onClick={() => setConfirmId(null)}>
                    Отмена
                  </button>
                </span>
              ) : (
                <button
                  className="button-quiet"
                  type="button"
                  onClick={() => setConfirmId(kid.id)}
                >
                  Убрать
                </button>
              )}
            </li>
          ))}
        </ul>

        {remove.error && (
          <p className="alert" role="alert">
            {remove.error}
          </p>
        )}
      </section>

      <form className="card stack" onSubmit={handleAdd}>
        <h2>Добавить ребёнка</h2>

        <TextField
          label="Имя"
          value={firstName}
          onChange={setFirstName}
          maxLength={100}
          required
        />
        <TextField
          label="Год рождения (необязательно)"
          type="number"
          inputMode="numeric"
          value={birthYear}
          onChange={setBirthYear}
          min={1990}
          max={new Date().getFullYear()}
        />
        <TextField
          label="Заметка для учителя (необязательно)"
          value={note}
          onChange={setNote}
          maxLength={500}
        />

        {add.error && (
          <p className="alert" role="alert">
            {add.error}
          </p>
        )}

        <button className="button" type="submit" disabled={add.pending}>
          {add.pending ? 'Добавляем…' : 'Добавить'}
        </button>
      </form>
    </main>
  )
}
