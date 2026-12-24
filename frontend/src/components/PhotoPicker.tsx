import { useState } from 'react'
import { photoToDataUrl } from '../imageFile'
import { useI18n } from '../i18n/useI18n'

const MAX = 3

/** Выбор до трёх фото: картинки сжимаются в браузере и уходят вместе с отзывом. */
export function PhotoPicker({ photos, onChange }: { photos: string[]; onChange(next: string[]): void }) {
  const { t } = useI18n()
  const [error, setError] = useState<string | null>(null)

  async function add(files: FileList | null) {
    if (!files) return

    setError(null)
    const added: string[] = []

    try {
      for (const file of Array.from(files).slice(0, MAX - photos.length)) {
        added.push(await photoToDataUrl(file))
      }
    } catch {
      setError(t('reviews.photoTooBig'))
    }

    if (added.length > 0) onChange([...photos, ...added])
  }

  return (
    <div className="stack">
      <span className="field-label">{t('reviews.photos')}</span>

      {photos.length > 0 && (
        <div className="photo-row">
          {photos.map((photo, index) => (
            <div className="photo-item" key={index}>
              <img src={photo} alt="" />
              <button
                className="button-quiet"
                type="button"
                onClick={() => onChange(photos.filter((_, i) => i !== index))}
              >
                {t('reviews.removePhoto')}
              </button>
            </div>
          ))}
        </div>
      )}

      {photos.length < MAX && (
        <label className="button-quiet file-button">
          {t('reviews.addPhoto')}
          <input
            type="file"
            accept="image/*"
            multiple
            hidden
            onChange={(event) => {
              void add(event.target.files)
              event.target.value = ''
            }}
          />
        </label>
      )}

      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}
    </div>
  )
}
