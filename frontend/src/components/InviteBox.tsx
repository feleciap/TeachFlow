import { useState } from 'react'
import type { Invite } from '../types'

async function copy(text: string): Promise<boolean> {
  try {
    await navigator.clipboard.writeText(text)
    return true
  } catch {
    return false
  }
}

/** Готовая ссылка-приглашение с кнопкой «Скопировать». */
export function InviteBox({ invite }: { invite: Invite }) {
  const [copied, setCopied] = useState<string | null>(null)

  const links = [
    invite.bot_link && { label: 'Ссылка для Telegram', value: invite.bot_link },
    invite.web_link && { label: 'Ссылка для сайта', value: invite.web_link },
  ].filter((item): item is { label: string; value: string } => Boolean(item))

  return (
    <div className="stack invite-box">
      <p className="hint">Ссылка действует до {invite.expires_at.slice(0, 10)}. Отправьте её человеку лично.</p>

      {links.length === 0 && (
        <p className="alert" role="alert">
          Ссылки пока нельзя собрать: в настройках сервера не заданы BOT_USERNAME и WEBAPP_URL.
        </p>
      )}

      {links.map((link) => (
        <div className="stack" key={link.label}>
          <span className="field-label">{link.label}</span>
          <input readOnly value={link.value} onFocus={(event) => event.target.select()} />
          <button
            className="button-quiet"
            type="button"
            onClick={() =>
              void copy(link.value).then((ok) => setCopied(ok ? link.label : null))
            }
          >
            {copied === link.label ? 'Скопировано' : 'Скопировать'}
          </button>
        </div>
      ))}
    </div>
  )
}
