import { useState } from 'react'
import { useAuth } from '../auth/useAuth'
import { ChildrenScreen } from './ChildrenScreen'
import { HomeScreen } from './HomeScreen'
import { ScheduleScreen } from './ScheduleScreen'
import { WorkingHoursScreen } from './WorkingHoursScreen'

type Tab = 'schedule' | 'children' | 'hours' | 'profile'

const TAB_LABELS: Record<Tab, string> = {
  schedule: 'Расписание',
  children: 'Дети',
  hours: 'Часы',
  profile: 'Профиль',
}

export function AppShell() {
  const { user } = useAuth()
  const [tab, setTab] = useState<Tab>('schedule')

  const tabs: Tab[] = ['schedule']

  if (user?.role === 'parent') tabs.push('children')
  if (user?.role === 'teacher') tabs.push('hours')

  tabs.push('profile')

  return (
    <div className="app">
      {tab === 'schedule' && <ScheduleScreen />}
      {tab === 'children' && <ChildrenScreen />}
      {tab === 'hours' && <WorkingHoursScreen />}
      {tab === 'profile' && <HomeScreen />}

      <nav className="tabbar" aria-label="Разделы">
        {tabs.map((id) => (
          <button
            key={id}
            type="button"
            className="tab"
            aria-current={tab === id ? 'page' : undefined}
            onClick={() => setTab(id)}
          >
            {TAB_LABELS[id]}
          </button>
        ))}
      </nav>
    </div>
  )
}
