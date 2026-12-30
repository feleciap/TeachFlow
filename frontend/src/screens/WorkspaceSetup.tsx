import { useState, type FormEvent } from 'react'
import { TextField } from '../components/TextField'
import { useSubmit } from '../hooks/useSubmit'
import { useI18n } from '../i18n/useI18n'
import { parseLink, setPendingInvite } from '../invite'
import { useWorkspace } from '../workspace/useWorkspace'

/** Вошёл и ни к кому не привязан. Родитель и ученик вставляют ссылку от учителя, учитель создаёт свою страницу. */
export function WorkspaceSetup({ onInvite }: { onInvite(token: string): void }) {
  const { t } = useI18n()
  const { create, join } = useWorkspace()
  const { pending, error, run } = useSubmit()
  const joining = useSubmit()
  const [name, setName] = useState('')
  const [link, setLink] = useState('')
  const [teacher, setTeacher] = useState(false)
  const parsed = parseLink(link)

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    void run(() => create(name))
  }

  function connect() {
    if (!parsed) return

    if (parsed.type === 'invite') {
      setPendingInvite(parsed.token)
      onInvite(parsed.token)
      return
    }

    void joining.run(() => join(parsed.slug))
  }

  return (
    <main className="screen">
      <header className="stack">
        <h1>{t('setup.title')}</h1>
      </header>

      <section className="card stack">
        <h2>{t('setup.parentTitle')}</h2>
        <p className="hint">{t('setup.parentHint')}</p>
        <TextField
          label={t('guest.linkLabel')}
          value={link}
          onChange={setLink}
          placeholder={t('guest.linkPlaceholder')}
        />
        {link.trim() !== '' && parsed === null && <p className="hint">{t('guest.linkInvalid')}</p>}
        {joining.error && (
          <p className="alert" role="alert">
            {joining.error}
          </p>
        )}
        <button className="button" type="button" disabled={joining.pending || parsed === null} onClick={connect}>
          {joining.pending ? t('setup.connecting') : t('setup.goToTeacher')}
        </button>
      </section>

      {!teacher ? (
        <button className="button-quiet" type="button" onClick={() => setTeacher(true)}>
          {t('setup.iAmTeacher')}
        </button>
      ) : (
        <form className="card stack" onSubmit={handleSubmit}>
          <h2>{t('setup.teacherTitle')}</h2>
          <p className="hint">{t('setup.teacherHint')}</p>
          <TextField
            label={t('setup.nameLabel')}
            value={name}
            onChange={setName}
            placeholder={t('setup.namePlaceholder')}
            maxLength={120}
            required
          />
          {error && (
            <p className="alert" role="alert">
              {error}
            </p>
          )}
          <button className="button" type="submit" disabled={pending || name.trim() === ''}>
            {pending ? t('setup.creating') : t('setup.create')}
          </button>
        </form>
      )}
    </main>
  )
}
