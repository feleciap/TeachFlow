import { useState, type FormEvent } from 'react'
import { useAuth } from '../auth/useAuth'
import { RoleOptions } from '../components/RoleOptions'
import { useSubmit } from '../hooks/useSubmit'
import type { Role } from '../types'

export function RolePickerScreen() {
  const { chooseRole, user } = useAuth()
  const { pending, error, run } = useSubmit()
  const [role, setRole] = useState<Role | null>(null)

  function handleSubmit(event: FormEvent) {
    event.preventDefault()

    if (!role) return

    void run(() => chooseRole(role))
  }

  return (
    <main className="screen">
      <header className="stack">
        <span className="brand">TeachFlow</span>
        <h1>{user?.first_name ? `${user.first_name}, кто вы в TeachFlow?` : 'Кто вы в TeachFlow?'}</h1>
        <p className="lead">
          Роль выбирается один раз: от неё зависит, какие данные вы видите.
        </p>
      </header>

      <form className="stack" onSubmit={handleSubmit}>
        <RoleOptions value={role} onChange={setRole} />

        {error && (
          <p className="alert" role="alert">
            {error}
          </p>
        )}

        <button className="button" type="submit" disabled={pending || !role}>
          {pending ? 'Сохраняем…' : 'Продолжить'}
        </button>
      </form>
    </main>
  )
}
