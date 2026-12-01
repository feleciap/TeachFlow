import { useState } from 'react'
import { useAuth } from '../auth/useAuth'
import { LoginScreen } from './LoginScreen'
import { ScheduleScreen } from './ScheduleScreen'

/** Что видит человек без входа: расписание. Вход и запись по кнопке. */
export function GuestApp() {
  const { telegramError } = useAuth()
  // Если в Telegram вход не удался, сразу показываем причину и вход по почте.
  const [view, setView] = useState<'schedule' | 'login'>(telegramError ? 'login' : 'schedule')

  if (view === 'login') {
    return <LoginScreen onBack={() => setView('schedule')} />
  }

  return <ScheduleScreen onLogin={() => setView('login')} />
}
