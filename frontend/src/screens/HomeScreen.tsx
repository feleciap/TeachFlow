import { useAuth } from '../auth/useAuth'
import { EmailAccess } from '../components/EmailAccess'
import { TeamSection } from '../components/TeamSection'
import { roleLabel } from '../roles'

// Разделы, которые ещё в разработке.
const COMING = ['Домашние задания', 'Комментарии для родителей', 'Отзывы', 'Уведомления в Telegram']

export function HomeScreen() {
  const { user, signOut } = useAuth()

  if (!user) return null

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

      {user.role === 'teacher' && <TeamSection />}

      <EmailAccess />

      <section className="card stack">
        <h2>Скоро</h2>
        <ul className="section-list">
          {COMING.map((title) => (
            <li key={title}>
              <span>{title}</span>
              <span className="tag">В разработке</span>
            </li>
          ))}
        </ul>
      </section>

      <button className="button-quiet" type="button" onClick={() => void signOut()}>
        Выйти из аккаунта
      </button>
    </main>
  )
}
