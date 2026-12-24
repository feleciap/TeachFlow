import { useState, type ReactNode } from 'react'
import { formatShortDay } from '../dates'
import { useI18n } from '../i18n/useI18n'
import type { Review } from '../types'

export function Stars({ value }: { value: number }) {
  return (
    <span className="stars" role="img" aria-label={`${value} / 5`}>
      {'★'.repeat(value)}
      <span className="stars-off">{'★'.repeat(5 - value)}</span>
    </span>
  )
}

/** Один отзыв: оценка, текст, фото (по нажатию крупно) и ссылка на оригинал для внешних. */
export function ReviewCard({ review, actions }: { review: Review; actions?: ReactNode }) {
  const { t } = useI18n()
  const [open, setOpen] = useState<string | null>(null)

  return (
    <article className={review.hidden ? 'review review-hidden' : 'review'}>
      <header className="row row-between">
        <strong>{review.author_name}</strong>
        {review.rating !== null && <Stars value={review.rating} />}
      </header>

      <span className="hint">
        {formatShortDay(review.created_at.slice(0, 10))}
        {review.kind === 'external' && ` · ${review.source ? t('reviews.fromSource', { source: review.source }) : t('reviews.external')}`}
        {review.hidden && ' · скрыт'}
      </span>

      {review.text && <p className="review-text">{review.text}</p>}

      {review.photos.length > 0 && (
        <div className="photo-row">
          {review.photos.map((photo, index) => (
            <button className="photo-thumb" type="button" key={index} onClick={() => setOpen(open === photo ? null : photo)}>
              <img src={photo} alt="" />
            </button>
          ))}
        </div>
      )}

      {open && <img className="photo-big" src={open} alt="" onClick={() => setOpen(null)} />}

      {review.link && (
        <a href={review.link} target="_blank" rel="noopener noreferrer nofollow">
          {t('reviews.openOriginal')}
        </a>
      )}

      {actions}
    </article>
  )
}
