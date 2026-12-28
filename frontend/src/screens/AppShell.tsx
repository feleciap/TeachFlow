import { usePersistentState } from '../hooks/usePersistentState'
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
  const tabs: Tab[] = isStaff
    ? ['schedule', 'students', 'slots', 'materials', 'reviews', 'profile']
    : ['home', 'profile']

  // Обновили страницу: остаёмся в том же разделе, а не уходим на главную.
  const [tab, setTab] = usePersistentState<Tab>(
    'tab',
    isStaff ? 'schedule' : 'home',
    (raw) => (tabs.includes(raw as Tab) ? (raw as Tab) : undefined),
  )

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
