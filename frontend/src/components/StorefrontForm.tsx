import { useRef, useState, type FormEvent } from 'react'
import { updateWorkspace } from '../api/workspaces'
import { useSubmit } from '../hooks/useSubmit'
import { useI18n } from '../i18n/useI18n'
import { imageToDataUrl } from '../imageFile'
import type { TeachingFormat } from '../types'
import { useWorkspace } from '../workspace/useWorkspace'
import { TextArea } from './TextArea'
import { TextField } from './TextField'

const FORMATS: TeachingFormat[] = ['in_person', 'online', 'both']

/** Учитель правит то, что видят родители на его странице. */
export function StorefrontForm() {
  const { current, reload } = useWorkspace()
  const { t } = useI18n()
  const { pending, error, run } = useSubmit()
  const fileInput = useRef<HTMLInputElement>(null)

  const [name, setName] = useState(current?.name ?? '')
  const [about, setAbout] = useState(current?.about ?? '')
  const [price, setPrice] = useState(current?.lesson_price?.toString() ?? '')
  const [city, setCity] = useState(current?.city ?? '')
  const [format, setFormat] = useState<string>(current?.teaching_format ?? '')
  const [phone, setPhone] = useState(current?.contact_phone ?? '')
  const [telegram, setTelegram] = useState(current?.contact_telegram ?? '')
  const [whatsapp, setWhatsapp] = useState(current?.contact_whatsapp ?? '')
  const [photo, setPhoto] = useState<string | null>(current?.photo ?? null)
  const [photoError, setPhotoError] = useState(false)
  const [saved, setSaved] = useState(false)

  if (!current) return null

  const orNull = (value: string) => value.trim() || null

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setSaved(false)

    void run(async () => {
      await updateWorkspace({
        name: name.trim(),
        about: orNull(about),
        lesson_price: price.trim() === '' ? null : Number(price.trim()),
        city: orNull(city),
        teaching_format: (format || null) as TeachingFormat | null,
        contact_phone: orNull(phone),
        contact_telegram: orNull(telegram),
        contact_whatsapp: orNull(whatsapp),
        photo,
      })
      await reload()
      setSaved(true)
    })
  }

  async function handleFile(file: File | undefined) {
    if (!file) return

    setPhotoError(false)

    try {
      setPhoto(await imageToDataUrl(file))
    } catch {
      setPhotoError(true)
    }
  }

  const priceValid = price.trim() === '' || (/^\d+$/.test(price.trim()) && Number(price) <= 1_000_000)

  return (
    <form className="card stack" onSubmit={handleSubmit}>
      <h2>{t('storeForm.title')}</h2>
      <p className="hint">{t('storeForm.hint')}</p>

      <div className="photo-field">
        {photo ? <img className="storefront-photo" src={photo} alt="" /> : <div className="storefront-photo photo-empty" aria-hidden="true" />}
        <div className="stack">
          <span className="field-label">{t('storeForm.photo')}</span>
          <input
            ref={fileInput}
            type="file"
            accept="image/*"
            hidden
            onChange={(event) => {
              void handleFile(event.target.files?.[0])
              event.target.value = ''
            }}
          />
          <div className="booking-actions">
            <button className="button-quiet" type="button" onClick={() => fileInput.current?.click()}>
              {photo ? t('storeForm.photoChange') : t('storeForm.photoChoose')}
            </button>
            {photo && (
              <button className="button-quiet" type="button" onClick={() => setPhoto(null)}>
                {t('storeForm.photoRemove')}
              </button>
            )}
          </div>
          {photoError && (
            <p className="alert" role="alert">
              {t('storeForm.photoError')}
            </p>
          )}
        </div>
      </div>

      <TextField label={t('storeForm.name')} value={name} onChange={setName} maxLength={120} required />
      <TextArea
        label={t('storeForm.about')}
        value={about}
        onChange={setAbout}
        maxLength={2000}
        rows={5}
        placeholder={t('storeForm.aboutPlaceholder')}
      />
      <TextField
        label={t('storeForm.price')}
        value={price}
        onChange={setPrice}
        inputMode="numeric"
        placeholder={t('storeForm.pricePlaceholder')}
      />
      <TextField label={t('storeForm.city')} value={city} onChange={setCity} maxLength={100} />

      <div className="field">
        <label className="field-label" htmlFor="store-format">
          {t('storeForm.format')}
        </label>
        <select id="store-format" value={format} onChange={(event) => setFormat(event.target.value)}>
          <option value="">{t('storeForm.formatNone')}</option>
          {FORMATS.map((item) => (
            <option key={item} value={item}>
              {t(`store.format.${item}`)}
            </option>
          ))}
        </select>
      </div>

      <TextField label={t('storeForm.phone')} value={phone} onChange={setPhone} inputMode="tel" maxLength={20} />
      <TextField label={t('storeForm.telegram')} value={telegram} onChange={setTelegram} maxLength={40} />
      <TextField label={t('storeForm.whatsapp')} value={whatsapp} onChange={setWhatsapp} inputMode="tel" maxLength={20} />

      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}
      {saved && <p className="hint">{t('common.saved')}</p>}

      <button className="button" type="submit" disabled={pending || name.trim() === '' || !priceValid}>
        {pending ? t('common.saving') : t('common.save')}
      </button>
    </form>
  )
}
