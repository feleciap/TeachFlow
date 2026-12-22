import { useState, type FormEvent } from 'react'
import { TextField } from '../components/TextField'
import { useSubmit } from '../hooks/useSubmit'
import { useI18n } from '../i18n/useI18n'
import { parseJoinSlug } from '../invite'
import { useWorkspace } from '../workspace/useWorkspace'

/** Вошёл и ни к кому не привязан: регистрация делает человека учителем, он создаёт свою страницу. */
export function WorkspaceSetup() {
  const { t } = useI18n()
  const { create, join } = useWorkspace()
  const { pending, error, run } = useSubmit()
  const joining = useSubmit()
  const [name, setName] = useState('')
  const [link, setLink] = useState('')
  const slug = parseJoinSlug(link)

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    void run(() => create(name))
  }

  return (
    <main className="screen">
      <header className="stack">
        <h1>{t('setup.title')}</h1>
      </header>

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

      <section className="stack">
        <h3>{t('setup.parentTitle')}</h3>
        <p className="hint">{t('setup.parentHint')}</p>
        <TextField
          label={t('guest.linkLabel')}
          value={link}
          onChange={setLink}
          placeholder={t('guest.linkPlaceholder')}
        />
        {joining.error && (
          <p className="alert" role="alert">
            {joining.error}
          </p>
        )}
        <button
          className="button-quiet"
          type="button"
          disabled={joining.pending || slug === null}
          onClick={() => slug && void joining.run(() => join(slug))}
        >
          {joining.pending ? t('setup.connecting') : t('setup.goToTeacher')}
        </button>
      </section>
    </main>
  )
}
