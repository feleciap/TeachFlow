import { useAuth } from '../auth/useAuth'
import { EmailAccess } from '../components/EmailAccess'
import { roleLabel } from '../roles'
import type { Role } from '../types'

// Разделы, которые ещё в разработке. Расписание и дети уже есть на своих вкладках.
const SECTIONS: Record<Role, string[]> = {
  teacher: ['Домашние задания', 'Комментарии для родителей', 'Отзывы'],
  student: ['Домашние задания'],
  parent: ['Домашние задания и комментарии учителя'],
}

export function HomeScreen() {
  const { user, signOut, inTelegram } = useAuth()

  if (!user?.role) return null

  const displayName = user.first_name ?? user.username ?? 'друг'

  return (
    <main className="screen">
      <header className="stack">
        <span className="brand">TeachFlow</span>
        <h1>Привет, {displayName}</h1>
        <p className="role-chip" data-role={user.role}>
          {roleLabel(user.role)}
        </p>
      </header>

      <section className="card stack">
        <h2>Скоро</h2>
        <ul className="section-list">
          {SECTIONS[user.role].map((title) => (
            <li key={title}>
              <span>{title}</span>
              <span className="tag">В разработке</span>
            </li>
          ))}
        </ul>
      </section>

      <EmailAccess />

      {!inTelegram && (
        <button className="button-quiet" type="button" onClick={() => void signOut()}>
          Выйти
        </button>
      )}
    </main>
  )
}
