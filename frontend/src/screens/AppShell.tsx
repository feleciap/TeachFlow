import { useState } from 'react'
import { useI18n } from '../i18n/useI18n'
import { useWorkspace } from '../workspace/useWorkspace'
import { HomeScreen } from './HomeScreen'
import { ParentHome } from './ParentHome'
import { MaterialsScreen } from './MaterialsScreen'
import { ReviewsScreen } from './ReviewsScreen'
import { ScheduleScreen } from './ScheduleScreen'
import { SlotsScreen } from './SlotsScreen'
import { StudentsScreen } from './StudentsScreen'

type Tab = 'home' | 'schedule' | 'students' | 'slots' | 'materials' | 'reviews' | 'profile'

export function AppShell() {
  const { current, isStaff } = useWorkspace()
  const { t } = useI18n()
  const [tab, setTab] = useState<Tab>(isStaff ? 'schedule' : 'home')

  const tabs: Tab[] = isStaff
    ? ['schedule', 'students', 'slots', 'materials', 'reviews', 'profile']
    : ['home', 'profile']

  return (
    // key: при смене учителя все экраны создаются заново и не показывают чужие данные.
    <div className="app" key={current?.id}>
      {tab === 'schedule' && <ScheduleScreen />}
      {tab === 'home' && <ParentHome />}
      {tab === 'students' && <StudentsScreen />}
      {tab === 'slots' && <SlotsScreen />}
      {tab === 'materials' && <MaterialsScreen />}
      {tab === 'reviews' && <ReviewsScreen />}
      {tab === 'profile' && <HomeScreen />}

      <nav className="tabbar" aria-label={t('tab.nav')}>
        {tabs.map((id) => (
          <button
            key={id}
            type="button"
            className="tab"
            aria-current={tab === id ? 'page' : undefined}
            onClick={() => setTab(id)}
          >
            {t(`tab.${id}`)}
          </button>
        ))}
      </nav>
    </div>
  )
}
