import { useState } from 'react'
import { getMyStudents } from '../api/people'
import { ScreenFade } from '../components/ScreenFade'
import { useLoad } from '../hooks/useLoad'
import { usePersistentState } from '../hooks/usePersistentState'
import { BackBar, BigButtons, type BigButton } from '../components/BigButtons'
import { Storefront } from '../components/Storefront'
import { useAuth } from '../auth/useAuth'
import { useI18n } from '../i18n/useI18n'
import { useOptionalWorkspace } from '../workspace/useWorkspace'
import { ChildrenScreen } from './ChildrenScreen'
import { GamesScreen } from './GamesScreen'
import { CommentsScreen } from './CommentsScreen'
import { HomeworkScreen } from './HomeworkScreen'
import { MaterialsScreen } from './MaterialsScreen'
import { OnlineScreen } from './OnlineScreen'
import { ReviewsScreen } from './ReviewsScreen'
import { ScheduleScreen } from './ScheduleScreen'

type View = 'schedule' | 'homework' | 'comments' | 'reviews' | 'online' | 'materials' | 'children' | 'games'

/** Главная страница учителя для родителя и для гостя: сначала рассказ об учителе, ниже большие кнопки.
 * slug: учитель из ссылки (гость). Вошедший родитель берёт учителя из выбранного пространства. */
export function ParentHome({ slug, onLogin }: { slug?: string; onLogin?: () => void }) {
  const { user } = useAuth()
  const workspace = useOptionalWorkspace()
  const { t } = useI18n()
  const [view, setView] = usePersistentState<View | null>('home-view', null, (raw) =>
    raw === null || ['schedule', 'homework', 'comments', 'reviews', 'online', 'materials', 'children', 'games'].includes(raw as string)
      ? (raw as View | null)
      : undefined,
  )
  const [needLogin, setNeedLogin] = useState(false)

  const signedIn = user !== null
  const mine = useLoad(
    async () => (user === null ? null : await getMyStudents()),
    `home-mine|${user?.id ?? 'guest'}`,
  )
  const childOnly = mine.data?.child_only === true
  const teacherSlug = workspace?.current?.slug ?? slug ?? ''

  const buttons: BigButton[] = [
    { id: 'schedule', tone: 'schedule', icon: '📅', title: t('hub.schedule'), hint: t('hub.scheduleHint') },
    { id: 'homework', tone: 'homework', icon: '📚', title: t('hub.homework'), hint: t('hub.homeworkHint') },
    { id: 'comments', tone: 'comments', icon: '💬', title: t('hub.comments'), hint: t('hub.commentsHint') },
    { id: 'online', tone: 'online', icon: '🎥', title: t('hub.online'), hint: t('hub.onlineHint') },
    { id: 'materials', tone: 'materials', icon: '📖', title: t('hub.materials'), hint: t('hub.materialsHint') },
    { id: 'games', tone: 'students', icon: '🎮', title: t('hub.games'), hint: t('hub.gamesHint') },
    { id: 'reviews', tone: 'reviews', icon: '⭐', title: t('hub.reviews'), hint: t('hub.reviewsHint') },
  ]

  function pick(id: string) {
    // Домашка и комментарии личные: гостя просим войти.
    if (!signedIn && ['homework', 'comments', 'online', 'materials'].includes(id)) {
      setNeedLogin(true)
      return
    }

    setNeedLogin(false)
    setView(id as View)
  }

  if (view) {
    return (
      <ScreenFade key={view}>
        <BackBar label={t('hub.back')} onBack={() => setView(null)} />
        {view === 'schedule' && (
          <ScheduleScreen slug={slug} onLogin={onLogin} storefront={false} />
        )}
        {view === 'homework' && <HomeworkScreen />}
        {view === 'comments' && <CommentsScreen />}
        {view === 'online' && <OnlineScreen />}
        {view === 'materials' && <MaterialsScreen />}
        {view === 'reviews' && <ReviewsScreen slug={teacherSlug} />}
        {view === 'children' && <ChildrenScreen />}
        {view === 'games' && <GamesScreen />}
      </ScreenFade>
    )
  }

  return (
    <main className="screen">
      {teacherSlug && <Storefront slug={teacherSlug} />}

      <BigButtons items={buttons} onPick={pick} />

      {needLogin && (
        <section className="card stack">
          <p>{t('hub.needLogin')}</p>
          <button className="button" type="button" onClick={onLogin}>
            {t('common.signIn')}
          </button>
        </section>
      )}

      {signedIn && !childOnly && (
        <button className="button-quiet" type="button" onClick={() => setView('children')}>
          {t('hub.children')}
        </button>
      )}
    </main>
  )
}
