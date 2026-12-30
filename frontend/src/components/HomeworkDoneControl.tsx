import { useEffect, useRef, useState } from 'react'
import { popIn } from '../motion'
import { setHomeworkDone } from '../api/learning'
import { useI18n } from '../i18n/useI18n'
import { useSubmit } from '../hooks/useSubmit'
import { PhotoGallery } from './PhotoGallery'
import { PhotoPicker } from './PhotoPicker'

/** Родитель отмечает задание сделанным и по желанию прикладывает фото работы. */
export function HomeworkDoneControl({
  homeworkId,
  studentId,
  done,
  answerPhotos,
  onChanged,
}: {
  homeworkId: number
  studentId: number
  done: boolean
  answerPhotos: string[]
  onChanged(): void
}) {
  const { t } = useI18n()
  const { pending, error, run } = useSubmit()
  const [open, setOpen] = useState(false)
  const [photos, setPhotos] = useState<string[]>([])
  const badge = useRef<HTMLSpanElement>(null)
  const wasDone = useRef(done)

  useEffect(() => {
    if (done && !wasDone.current) popIn(badge.current)
    wasDone.current = done
  }, [done])

  function mark(next: boolean, withPhotos?: string[]) {
    void run(async () => {
      await setHomeworkDone(homeworkId, studentId, next, withPhotos)
      setOpen(false)
      setPhotos([])
      onChanged()
    })
  }

  return (
    <div className="stack">
      {done && answerPhotos.length > 0 && (
        <>
          <span className="hint">{t('hw.yourWork')}</span>
          <PhotoGallery photos={answerPhotos} />
        </>
      )}

      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}

      {done ? (
        <div className="booking-actions">
          <span ref={badge} className="done-badge" aria-hidden="true">
            ✓
          </span>
          <button className="button-quiet" type="button" disabled={pending} onClick={() => mark(false)}>
            {t('hw.undo')}
          </button>
        </div>
      ) : open ? (
        <div className="stack">
          <PhotoPicker photos={photos} onChange={setPhotos} />
          <button className="button button-small" type="button" disabled={pending} onClick={() => mark(true, photos)}>
            {pending ? t('common.saving') : t('hw.markDone')}
          </button>
          <button className="button-quiet" type="button" onClick={() => setOpen(false)}>
            {t('common.cancel')}
          </button>
        </div>
      ) : (
        <div className="booking-actions">
          <button className="button button-small" type="button" disabled={pending} onClick={() => mark(true)}>
            {t('hw.markDone')}
          </button>
          <button className="button-quiet" type="button" onClick={() => setOpen(true)}>
            {t('hw.withPhoto')}
          </button>
        </div>
      )}
    </div>
  )
}
