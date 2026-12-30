import { useState, type FormEvent } from 'react'
import {
  addExternalReview,
  deleteMyReview,
  deleteReview,
  getManageReviews,
  getMyReview,
  getPublicReviews,
  saveMyReview,
  setReviewHidden,
} from '../api/reviews'
import { useAuth } from '../auth/useAuth'
import { PhotoPicker } from '../components/PhotoPicker'
import { ReviewCard, Stars } from '../components/ReviewCard'
import { TextArea } from '../components/TextArea'
import { TextField } from '../components/TextField'
import { useLoad } from '../hooks/useLoad'
import { useSubmit } from '../hooks/useSubmit'
import { useI18n } from '../i18n/useI18n'
import { useOptionalWorkspace } from '../workspace/useWorkspace'
import { getMyStudents } from '../api/people'

/** Отзывы о учителе. Читать может любой гость, писать родитель, а учитель добавляет отзывы с других площадок. */
export function ReviewsScreen({ slug }: { slug?: string }) {
  const { user } = useAuth()
  const workspace = useOptionalWorkspace()
  const { t } = useI18n()
  const staff = workspace?.isStaff ?? false
  const teacherSlug = workspace?.current?.slug ?? slug ?? ''

  const reviews = useLoad(
    () => (staff ? getManageReviews() : getPublicReviews(teacherSlug)),
    `reviews|${staff}|${teacherSlug}`,
  )
  const data = reviews.data

  return (
    <main className="screen">
      <header className="stack">
        <h1>{t('hub.reviews')}</h1>
        {data && data.count > 0 && data.average !== null && (
          <p className="row">
            <Stars value={Math.round(data.average)} />
            <strong>{data.average.toFixed(1)}</strong>
            <span className="hint">{t('reviews.count', { count: data.count })}</span>
          </p>
        )}
      </header>

      {reviews.error && (
        <p className="alert" role="alert">
          {reviews.error}
        </p>
      )}

      {!staff && user === null && <p className="hint">{t('reviews.loginHint')}</p>}
      {!staff && user !== null && <ParentReviewForm onSaved={reviews.reload} />}
      {staff && <ExternalReviewForm onSaved={reviews.reload} />}

      {data && data.items.length === 0 && <p className="hint">{t('reviews.empty')}</p>}

      <section className="stack">
        {data?.items.map((review) => (
          <ReviewCard
            key={review.id}
            review={review}
            actions={staff ? <StaffActions id={review.id} kind={review.kind} hidden={review.hidden} onChanged={reviews.reload} /> : undefined}
          />
        ))}
      </section>
    </main>
  )
}

function StaffActions({
  id,
  kind,
  hidden,
  onChanged,
}: {
  id: number
  kind: string
  hidden: boolean
  onChanged(): void
}) {
  const { pending, error, run } = useSubmit()
  const [confirm, setConfirm] = useState(false)

  return (
    <div className="stack">
      <div className="row">
        <button
          className="button-quiet"
          type="button"
          disabled={pending}
          onClick={() =>
            void run(async () => {
              await setReviewHidden(id, !hidden)
              onChanged()
            })
          }
        >
          {hidden ? 'Показать' : 'Скрыть'}
        </button>

        {kind === 'external' &&
          (confirm ? (
            <button
              className="button-danger"
              type="button"
              disabled={pending}
              onClick={() =>
                void run(async () => {
                  await deleteReview(id)
                  onChanged()
                })
              }
            >
              Точно удалить
            </button>
          ) : (
            <button className="button-quiet" type="button" onClick={() => setConfirm(true)}>
              Удалить
            </button>
          ))}
      </div>
      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}
    </div>
  )
}

/** Родитель: пишет свой отзыв или правит прежний (один отзыв на человека). */
function ParentReviewForm({ onSaved }: { onSaved(): void }) {
  const { t } = useI18n()
  const workspace = useOptionalWorkspace()
  const mine = useLoad(getMyReview, 'my-review')
  const students = useLoad(getMyStudents, 'review-students')
  const { pending, error, run } = useSubmit()
  const [draft, setDraft] = useState<{ rating: number; text: string; photos: string[] } | null>(null)

  // Не родитель в этом пространстве (например, учитель в чужом): форму не показываем.
  if (workspace && workspace.isStaff) return null
  // Ученик (ребёнок) отзывы не пишет, это делает родитель.
  if (students.data?.child_only) return null

  const existing = mine.data
  const form = draft ?? {
    rating: existing?.rating ?? 5,
    text: existing?.text ?? '',
    photos: existing?.photos ?? [],
  }

  function handleSubmit(event: FormEvent) {
    event.preventDefault()

    void run(async () => {
      await saveMyReview(form)
      setDraft(null)
      mine.reload()
      onSaved()
    })
  }

  return (
    <form className="card stack" onSubmit={handleSubmit}>
      <h2>{existing ? t('reviews.edit') : t('reviews.write')}</h2>

      <div className="field">
        <span className="field-label">{t('reviews.rating')}</span>
        <div className="row" role="radiogroup" aria-label={t('reviews.rating')}>
          {[1, 2, 3, 4, 5].map((value) => (
            <button
              key={value}
              type="button"
              role="radio"
              aria-checked={form.rating === value}
              className={form.rating >= value ? 'star-button star-on' : 'star-button'}
              onClick={() => setDraft({ ...form, rating: value })}
            >
              ★
            </button>
          ))}
        </div>
      </div>

      <TextArea
        label={t('reviews.text')}
        value={form.text}
        onChange={(text) => setDraft({ ...form, text })}
        rows={4}
        minLength={3}
        maxLength={2000}
        required
      />

      <PhotoPicker photos={form.photos} onChange={(photos) => setDraft({ ...form, photos })} />

      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}

      <button className="button" type="submit" disabled={pending || form.text.trim().length < 3}>
        {pending ? t('reviews.sending') : t('reviews.send')}
      </button>

      {existing && (
        <button
          className="button-quiet"
          type="button"
          disabled={pending}
          onClick={() =>
            void run(async () => {
              await deleteMyReview()
              setDraft(null)
              mine.reload()
              onSaved()
            })
          }
        >
          {t('reviews.delete')}
        </button>
      )}
    </form>
  )
}

/** Учитель: переносит отзыв с другой площадки ссылкой, скриншотом или текстом. */
function ExternalReviewForm({ onSaved }: { onSaved(): void }) {
  const { pending, error, run } = useSubmit()
  const [open, setOpen] = useState(false)
  const [author, setAuthor] = useState('')
  const [source, setSource] = useState('')
  const [link, setLink] = useState('')
  const [text, setText] = useState('')
  const [rating, setRating] = useState('')
  const [photos, setPhotos] = useState<string[]>([])

  if (!open) {
    return (
      <button className="button" type="button" onClick={() => setOpen(true)}>
        Добавить отзыв с другой площадки
      </button>
    )
  }

  const filled = text.trim() !== '' || link.trim() !== '' || photos.length > 0

  return (
    <form
      className="card stack"
      onSubmit={(event: FormEvent) => {
        event.preventDefault()

        void run(async () => {
          await addExternalReview({
            author_name: author.trim(),
            source: source.trim() || undefined,
            link: link.trim() || undefined,
            text: text.trim() || undefined,
            rating: rating ? Number(rating) : undefined,
            photos,
          })
          setAuthor('')
          setSource('')
          setLink('')
          setText('')
          setRating('')
          setPhotos([])
          setOpen(false)
          onSaved()
        })
      }}
    >
      <h2>Отзыв с другой площадки</h2>
      <p className="hint">
        Добавьте отзыв, который вам написали на другом сайте: вставьте ссылку на него, приложите скриншот или
        перепишите текст. Достаточно чего-то одного.
      </p>

      <TextField label="Кто написал (имя)" value={author} onChange={setAuthor} maxLength={80} required />
      <TextField label="Где написан (например, Профи.ру)" value={source} onChange={setSource} maxLength={60} />
      <TextField
        label="Ссылка на отзыв (начинается с https://)"
        type="url"
        value={link}
        onChange={setLink}
        maxLength={500}
      />
      <TextArea label="Текст отзыва" value={text} onChange={setText} rows={3} maxLength={2000} />

      <div className="field">
        <label className="field-label" htmlFor="ext-rating">
          Оценка
        </label>
        <select id="ext-rating" value={rating} onChange={(event) => setRating(event.target.value)}>
          <option value="">Без оценки</option>
          {[5, 4, 3, 2, 1].map((value) => (
            <option key={value} value={value}>
              {'★'.repeat(value)}
            </option>
          ))}
        </select>
      </div>

      <PhotoPicker photos={photos} onChange={setPhotos} />

      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}

      <button className="button" type="submit" disabled={pending || !filled || author.trim() === ''}>
        {pending ? 'Сохраняем…' : 'Добавить отзыв'}
      </button>
      <button className="button-quiet" type="button" onClick={() => setOpen(false)}>
        Отмена
      </button>
    </form>
  )
}
