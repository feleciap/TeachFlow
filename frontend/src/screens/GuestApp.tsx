import { useState } from 'react'
import { useAuth } from '../auth/useAuth'
import { getPendingInvite } from '../invite'
import { LoginScreen } from './LoginScreen'
import { ScheduleScreen } from './ScheduleScreen'

/** Что видит человек без входа: расписание. Вход и запись по кнопке. */
export function GuestApp() {
  const { telegramError } = useAuth()
  // Если вход не удался или человек пришёл по приглашению, сразу показываем вход.
  const [view, setView] = useState<'schedule' | 'login'>(telegramError || getPendingInvite() ? 'login' : 'schedule')

  if (view === 'login') {
    return <LoginScreen onBack={() => setView('schedule')} />
  }

  return <ScheduleScreen onLogin={() => setView('login')} />
}
