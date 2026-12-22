import { useI18n } from '../i18n/useI18n'

/** Заготовка: отзывы появятся позже. */
export function ReviewsScreen() {
  const { t } = useI18n()

  return (
    <main className="screen">
      <header className="stack">
        <h1>{t('hub.reviews')}</h1>
      </header>
      <section className="card stack">
        <h2>{t('reviews.soonTitle')}</h2>
        <p className="hint">{t('reviews.soonText')}</p>
      </section>
    </main>
  )
}
