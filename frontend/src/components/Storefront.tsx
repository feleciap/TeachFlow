import { getPublicWorkspace } from '../api/workspaces'
import { useLoad } from '../hooks/useLoad'
import { useI18n } from '../i18n/useI18n'
import { formatMoney } from '../roles'
import type { PublicWorkspace } from '../types'

/** Витрина учителя: фото, название, описание, цена и контакты. Видна без входа. */
export function Storefront({ slug }: { slug: string }) {
  const { t } = useI18n()
  const info = useLoad(() => getPublicWorkspace(slug), slug)

  if (info.error) {
    return (
      <p className="alert" role="alert">
        {info.error}
      </p>
    )
  }

  const data = info.data

  if (!data) return null

  return <StorefrontCard data={data} t={t} />
}

type Translate = ReturnType<typeof useI18n>['t']

function StorefrontCard({ data, t }: { data: PublicWorkspace; t: Translate }) {
  const where = [data.city, data.teaching_format ? t(`store.format.${data.teaching_format}`) : null]
    .filter(Boolean)
    .join(' · ')

  const contacts = [
    data.contact_phone && { key: 'phone', label: data.contact_phone, href: `tel:${data.contact_phone.replace(/[^\d+]/g, '')}` },
    data.contact_telegram && { key: 'tg', label: `Telegram @${data.contact_telegram}`, href: `https://t.me/${data.contact_telegram}` },
    data.contact_whatsapp && { key: 'wa', label: `WhatsApp +${data.contact_whatsapp}`, href: `https://wa.me/${data.contact_whatsapp}` },
  ].filter((item): item is { key: string; label: string; href: string } => Boolean(item))

  return (
    <section className="card stack storefront">
      <div className="storefront-head">
        {data.photo && <img className="storefront-photo" src={data.photo} alt={t('store.photoAlt')} />}
        <div className="stack">
          <h2>{data.name}</h2>
          {where && <p className="hint">{where}</p>}
          {data.lesson_price !== null && (
            <p>
              <strong>{formatMoney(data.lesson_price)}</strong> <span className="hint">{t('store.perLesson')}</span>
            </p>
          )}
        </div>
      </div>

      {data.about && <p className="storefront-about">{data.about}</p>}

      {contacts.length > 0 && (
        <div className="storefront-contacts">
          {contacts.map((item) => (
            <a key={item.key} className="chip-link" href={item.href} target="_blank" rel="noopener noreferrer">
              {item.label}
            </a>
          ))}
        </div>
      )}
    </section>
  )
}
