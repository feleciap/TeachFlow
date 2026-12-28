import { getLessons } from '../api/schedule'
import { listParentRequests } from '../api/people'
import { OnlineSettings } from '../components/OnlineSettings'
import { BackBar, BigButtons, type BigButton } from '../components/BigButtons'
import { timeOf, toDateKey } from '../dates'
import { useAuth } from '../auth/useAuth'
import { useLoad } from '../hooks/useLoad'
import { usePersistentState } from '../hooks/usePersistentState'
import { useI18n } from '../i18n/useI18n'
import { studentName } from '../roles'
import { useWorkspace } from '../workspace/useWorkspace'
import { MaterialsScreen } from './MaterialsScreen'
import { ReviewsScreen } from './ReviewsScreen'
import { StaffSchedule } from './StaffSchedule'
import { StudentsScreen } from './StudentsScreen'

type View = 'schedule' | 'students' | 'materials' | 'reviews' | 'online'
const VIEWS: View[] = ['schedule', 'students', 'materials', 'reviews', 'online']

/** Главная учителя: занятия на сегодня и большие кнопки разделов. */
export function TeacherHome() {
  const { user } = useAuth()
  const { current } = useWorkspace()
  const { t } = useI18n()
  const [view, setView] = usePersistentState<View | null>('teacher-view', null, (raw) =>
    raw === null || VIEWS.includes(raw as View) ? (raw as View | null) : undefined,
  )

  const requests = useLoad(listParentRequests, 'home-requests')
  const today = toDateKey(new Date())
  const lessons = useLoad(() => getLessons(today, today), `home-today|${today}`)

  const buttons: BigButton[] = [
    { id: 'schedule', icon: '📅', tone: 'schedule', title: 'Расписание', hint: 'Календарь, неделя, разовые занятия' },
    {
      id: 'students',
      icon: '🧒',
      tone: 'students',
      title: 'Ученики',
      hint: 'Деньги, домашка, переписка',
      badge: requests.data?.length ?? 0,
    },
    { id: 'materials', icon: '📖', tone: 'materials', title: t('hub.materials'), hint: 'Учебники и задания, доступ' },
    { id: 'reviews', icon: '⭐', tone: 'reviews', title: t('hub.reviews'), hint: 'Отзывы родителей и с других сайтов' },
    { id: 'online', icon: '🎥', tone: 'online', title: t('hub.online'), hint: 'Ссылки на звонок и доску' },
  ]

  if (view) {
    return (
      <>
        <BackBar label={t('hub.back')} onBack={() => setView(null)} />
        {view === 'schedule' && <StaffSchedule />}
        {view === 'students' && <StudentsScreen onChanged={requests.reload} />}
        {view === 'materials' && <MaterialsScreen />}
        {view === 'reviews' && <ReviewsScreen />}
        {view === 'online' && (
          <main className="screen">
            <OnlineSettings />
          </main>
        )}
      </>
    )
  }

  const todays = (lessons.data ?? []).filter((lesson) => !lesson.cancelled && lesson.bookings.length > 0)

  return (
    <main className="screen">
      <header className="stack">
        <h1>{t('home.hello', { name: user?.first_name ?? user?.username ?? t('home.friend') })}</h1>
        {current && <p className="hint">{current.name}</p>}
      </header>

      <section className="card stack">
        <h2>Сегодня</h2>
        {lessons.loading && !lessons.data && <p className="hint">Загружаем…</p>}
        {lessons.data && todays.length === 0 && <p className="hint">На сегодня занятий нет.</p>}

        <div>
          {todays.map((lesson) => (
            <div className="today-lesson" key={lesson.start}>
              <span className="today-time">{timeOf(lesson.start)}</span>
              <span>
                {lesson.bookings.map((booking) => studentName(booking.student)).join(', ')}
                {lesson.title && <span className="hint"> · {lesson.title}</span>}
              </span>
            </div>
          ))}
        </div>
      </section>

      <BigButtons items={buttons} onPick={(id) => setView(id as View)} />
    </main>
  )
}
