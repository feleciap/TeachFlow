import { useState } from 'react'
import { useAuth } from '../auth/useAuth'
import { isStaff } from '../roles'
import { ChildrenScreen } from './ChildrenScreen'
import { HomeScreen } from './HomeScreen'
import { HomeworkScreen } from './HomeworkScreen'
import { ScheduleScreen } from './ScheduleScreen'
import { SlotsScreen } from './SlotsScreen'
import { StudentsScreen } from './StudentsScreen'

type Tab = 'schedule' | 'homework' | 'children' | 'students' | 'slots' | 'profile'

const TAB_LABELS: Record<Tab, string> = {
  schedule: 'Расписание',
  homework: 'Задания',
  children: 'Дети',
  students: 'Ученики',
  slots: 'Время',
  profile: 'Профиль',
}

export function AppShell() {
  const { user } = useAuth()
  const [tab, setTab] = useState<Tab>('schedule')

  const tabs: Tab[] = isStaff(user)
    ? ['schedule', 'students', 'slots', 'profile']
    : ['schedule', 'homework', 'children', 'profile']

  return (
    <div className="app">
      {tab === 'schedule' && <ScheduleScreen />}
      {tab === 'homework' && <HomeworkScreen />}
      {tab === 'children' && <ChildrenScreen />}
      {tab === 'students' && <StudentsScreen />}
      {tab === 'slots' && <SlotsScreen />}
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
