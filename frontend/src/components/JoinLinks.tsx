import QRCode from 'qrcode'
import { useEffect, useState, type FormEvent } from 'react'
import { updateWorkspace } from '../api/workspaces'
import { useSubmit } from '../hooks/useSubmit'
import { useI18n } from '../i18n/useI18n'
import { useWorkspace } from '../workspace/useWorkspace'
import { TextField } from './TextField'

async function copy(text: string): Promise<boolean> {
  try {
    await navigator.clipboard.writeText(text)
    return true
  } catch {
    return false
  }
}

/** QR-код со ссылкой: картинка для печати или отправки. */
function QrCode({ value, name }: { value: string; name: string }) {
  const { t } = useI18n()
  const [image, setImage] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false

    QRCode.toDataURL(value, { width: 480, margin: 2, errorCorrectionLevel: 'M' })
      .then((url) => {
        if (!cancelled) setImage(url)
      })
      .catch(() => {
        if (!cancelled) setImage(null)
      })

    return () => {
      cancelled = true
    }
  }, [value])

  if (!image) return null

  return (
    <div className="stack qr-box">
      <img className="qr-image" src={image} alt={t('links.qr')} width={240} height={240} />
      <a className="button-quiet" href={image} download={`${name}-qr.png`}>
        {t('links.qrDownload')}
      </a>
    </div>
  )
}

/** Имя, которое учитель выбирает для своей ссылки: сайт/t/имя. */
function SlugForm() {
  const { current, reload } = useWorkspace()
  const { t } = useI18n()
  const { pending, error, run } = useSubmit()
  const [slug, setSlug] = useState(current?.slug ?? '')

  if (!current) return null

  const clean = slug.trim().toLowerCase()
  const changed = clean !== current.slug

  function handleSubmit(event: FormEvent) {
    event.preventDefault()

    void run(async () => {
      await updateWorkspace({ slug: clean })
      await reload()
    })
  }

  return (
    <form className="stack" onSubmit={handleSubmit}>
      <TextField
        label={t('links.slug')}
        value={slug}
        onChange={setSlug}
        maxLength={32}
        minLength={4}
        pattern="[A-Za-z0-9\-]{4,32}"
        autoCapitalize="none"
        autoCorrect="off"
        spellCheck={false}
      />
      <p className="hint">{t('links.slugHint')}</p>

      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}

      {changed && (
        <button className="button button-small" type="submit" disabled={pending || clean.length < 4}>
          {pending ? t('common.saving') : t('links.slugSave')}
        </button>
      )}
    </form>
  )
}

/** Общая ссылка учителя: её отправляют родителям, чтобы они попали именно к нему. */
export function JoinLinks() {
  const { current, isOwner } = useWorkspace()
  const { t } = useI18n()
  const [copied, setCopied] = useState<string | null>(null)

  if (!current) return null

  // Главная ссылка одна: адрес сайта. Ссылка бота нужна тем, кто сидит в Telegram.
  const links = [
    current.web_link && { label: t('links.main'), value: current.web_link, hint: t('links.mainHint') },
    current.bot_link && { label: t('links.telegram'), value: current.bot_link, hint: t('links.telegramHint') },
  ].filter((item): item is { label: string; value: string; hint: string } => Boolean(item))

  return (
    <section className="card stack">
      <h2>{t('links.title')}</h2>

      {links.length === 0 && (
        <p className="alert" role="alert">
          {t('links.missing')}
        </p>
      )}

      {links.map((link, index) => (
        <div className="stack" key={link.label}>
          <span className="field-label">{link.label}</span>
          <p className="hint">{link.hint}</p>
          <input readOnly value={link.value} onFocus={(event) => event.target.select()} />
          <button
            className="button-quiet"
            type="button"
            onClick={() => void copy(link.value).then((ok) => setCopied(ok ? link.label : null))}
          >
            {copied === link.label ? t('links.copied') : t('links.copy')}
          </button>
          {index === 0 && <QrCode value={link.value} name={current.slug} />}
        </div>
      ))}

      {isOwner && <SlugForm key={current.slug} />}
    </section>
  )
}
