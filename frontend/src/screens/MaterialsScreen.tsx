import { useRef, useState, type FormEvent } from 'react'
import { usePersistentState } from '../hooks/usePersistentState'
import {
  addLink,
  createFolder,
  deleteFolder,
  deleteItem,
  downloadItem,
  getMaterials,
  updateFolder,
  updateItem,
  uploadFile,
} from '../api/materials'
import { listStudents } from '../api/people'
import { TextField } from '../components/TextField'
import { useLoad } from '../hooks/useLoad'
import { useSubmit } from '../hooks/useSubmit'
import { useI18n } from '../i18n/useI18n'
import { studentName } from '../roles'
import type { MaterialFolder, MaterialItem, Student, Visibility } from '../types'
import { useWorkspace } from '../workspace/useWorkspace'

function formatSize(bytes: number | null): string {
  if (bytes === null) return ''
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} КБ`

  return `${(bytes / (1024 * 1024)).toFixed(1)} МБ`
}

const ACCESS_LABEL: Record<Visibility, string> = {
  staff: '🔒 только я',
  all: '👥 все мои ученики',
  selected: '👤 выбранные ученики',
}

/** Материалы: папки с учебниками, файлами и ссылками. Учитель раскладывает и задаёт, кто что видит. */
export function MaterialsScreen() {
  const { t } = useI18n()
  const { isStaff } = useWorkspace()
  const materials = useLoad(getMaterials, 'materials')
  const students = useLoad(() => (isStaff ? listStudents() : Promise.resolve([] as Student[])), `mat-students|${isStaff}`)
  const [folderId, setFolderId] = usePersistentState<number | null>('materials-folder', null, (raw) =>
    raw === null || typeof raw === 'number' ? (raw as number | null) : undefined,
  )

  const folders: MaterialFolder[] = materials.data?.folders ?? []
  const byId = new Map<number, MaterialFolder>(folders.map((f) => [f.id, f]))
  const current = folderId !== null ? (byId.get(folderId) ?? null) : null

  // Родителю могла открыться подпапка без родительской: такую показываем в корне.
  const children = folders.filter((f) =>
    current ? f.parent_id === current.id : f.parent_id === null || !byId.has(f.parent_id),
  )

  const path: MaterialFolder[] = []

  for (let node = current; node; node = node.parent_id !== null ? (byId.get(node.parent_id) ?? null) : null) {
    path.unshift(node)
  }

  const used = materials.data?.used_bytes ?? null
  const limit = materials.data?.limit_bytes ?? null

  return (
    <main className="screen">
      <header className="stack">
        <h1>{t('hub.materials')}</h1>

        <nav className="row crumbs" aria-label={t('hub.materials')}>
          <button className="student-link" type="button" onClick={() => setFolderId(null)}>
            {t('materials.root')}
          </button>
          {path.map((folder) => (
            <span key={folder.id}>
              {' / '}
              <button className="student-link" type="button" onClick={() => setFolderId(folder.id)}>
                {folder.name}
              </button>
            </span>
          ))}
        </nav>

        {isStaff && used !== null && limit !== null && (
          <p className="hint">
            Занято {formatSize(used)} из {formatSize(limit)}
          </p>
        )}
      </header>

      {materials.error && (
        <p className="alert" role="alert">
          {materials.error}
        </p>
      )}

      {children.length > 0 && (
        <section className="stack">
          {children.map((folder) => (
            <button className="bigbutton" type="button" key={folder.id} onClick={() => setFolderId(folder.id)}>
              <span className="bigbutton-icon" aria-hidden="true">
                📁
              </span>
              <span className="bigbutton-text">
                <strong>{folder.name}</strong>
                <span className="hint">
                  {isStaff ? `${ACCESS_LABEL[folder.visibility]} (меняется внутри папки) · ` : ''}
                  {folder.items.length} материалов
                </span>
              </span>
            </button>
          ))}
        </section>
      )}

      {current && current.items.length > 0 && (
        <section className="card stack">
          {current.items.map((item) => (
            <ItemRow
              key={item.id}
              item={item}
              staff={isStaff}
              folders={folders}
              onChanged={materials.reload}
            />
          ))}
        </section>
      )}

      {materials.data && children.length === 0 && (!current || current.items.length === 0) && (
        <p className="hint">{t('materials.empty')}</p>
      )}

      {isStaff && (
        <StaffTools
          current={current}
          folders={folders}
          students={students.data ?? []}
          onChanged={materials.reload}
          onDeleted={() => setFolderId(current?.parent_id ?? null)}
        />
      )}
    </main>
  )
}

function ItemRow({
  item,
  staff,
  folders,
  onChanged,
}: {
  item: MaterialItem
  staff: boolean
  folders: MaterialFolder[]
  onChanged(): void
}) {
  const { t } = useI18n()
  const { pending, error, run } = useSubmit()
  const [confirm, setConfirm] = useState(false)

  return (
    <div className="stack">
      <div className="row row-between">
        <div className="child-info">
          <strong>{item.kind === 'file' ? '📄' : '🔗'} {item.title}</strong>
          {item.kind === 'file' && <span className="hint">{formatSize(item.size)}</span>}
        </div>

        {item.kind === 'link' && item.url ? (
          <a className="button button-small" href={item.url} target="_blank" rel="noopener noreferrer nofollow">
            {t('materials.open')}
          </a>
        ) : (
          <button
            className="button button-small"
            type="button"
            disabled={pending}
            onClick={() => void run(() => downloadItem(item.id, item.file_name ?? item.title))}
          >
            {t('materials.download')}
          </button>
        )}
      </div>

      {staff && (
        <div className="row">
          <select
            aria-label="Перенести в папку"
            value={item.folder_id}
            onChange={(event) =>
              void run(async () => {
                await updateItem(item.id, { folder_id: Number(event.target.value) })
                onChanged()
              })
            }
          >
            {folders.map((folder) => (
              <option key={folder.id} value={folder.id}>
                {folder.name}
              </option>
            ))}
          </select>

          {confirm ? (
            <button
              className="button-danger"
              type="button"
              disabled={pending}
              onClick={() =>
                void run(async () => {
                  await deleteItem(item.id)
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
          )}
        </div>
      )}

      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}
    </div>
  )
}

/** Всё, что учитель делает с папками: создать, добавить ссылку или файл, настроить доступ, удалить. */
function StaffTools({
  current,
  folders,
  students,
  onChanged,
  onDeleted,
}: {
  current: MaterialFolder | null
  folders: MaterialFolder[]
  students: Student[]
  onChanged(): void
  onDeleted(): void
}) {
  const { pending, error, run } = useSubmit()
  const fileInput = useRef<HTMLInputElement>(null)
  const [folderName, setFolderName] = useState('')
  const [title, setTitle] = useState('')
  const [url, setUrl] = useState('')
  const [settings, setSettings] = useState(true)
  const [confirm, setConfirm] = useState(false)

  return (
    <>
      <form
        className="card stack"
        onSubmit={(event: FormEvent) => {
          event.preventDefault()

          void run(async () => {
            await createFolder({ name: folderName.trim(), parent_id: current?.id ?? null })
            setFolderName('')
            onChanged()
          })
        }}
      >
        <h2>{current ? 'Новая подпапка' : 'Новая папка'}</h2>
        <TextField label="Название" value={folderName} onChange={setFolderName} maxLength={100} required />
        <p className="hint">
          {current
            ? 'Подпапка получит такой же доступ, как у этой папки. Его можно изменить.'
            : 'Новая папка в корне видна только вам. Доступ ученикам задаётся в настройках папки.'}
        </p>
        <button className="button" type="submit" disabled={pending || folderName.trim() === ''}>
          Создать папку
        </button>
      </form>

      {current ? (
        <>
          <form
            className="card stack"
            onSubmit={(event: FormEvent) => {
              event.preventDefault()

              void run(async () => {
                await addLink(current.id, { title: title.trim(), url: url.trim() })
                setTitle('')
                setUrl('')
                onChanged()
              })
            }}
          >
            <h2>Добавить в «{current.name}»</h2>

            <div className="stack">
              <span className="field-label">Файл (PDF, документ, фото, аудио, до 20 МБ)</span>
              <input
                ref={fileInput}
                type="file"
                multiple
                onChange={(event) => {
                  const files = Array.from(event.target.files ?? []) as File[]

                  event.target.value = ''

                  void run(async () => {
                    for (const file of files) {
                      await uploadFile(current.id, file)
                    }

                    onChanged()
                  })
                }}
              />
            </div>

            <p className="hint">Или ссылка: Google Диск, YouTube, сайт.</p>
            <TextField label="Название ссылки" value={title} onChange={setTitle} maxLength={150} />
            <TextField label="Адрес (https://…)" type="url" value={url} onChange={setUrl} maxLength={500} />
            <button className="button" type="submit" disabled={pending || title.trim() === '' || url.trim() === ''}>
              {pending ? 'Сохраняем…' : 'Добавить ссылку'}
            </button>
          </form>

          <section className="card stack">
            <button className="button-quiet" type="button" onClick={() => setSettings(!settings)}>
              {settings ? 'Скрыть доступ и настройки папки' : 'Доступ и настройки папки'}
            </button>

            {settings && (
              <FolderSettings
                key={current.id}
                folder={current}
                folders={folders}
                students={students}
                onChanged={onChanged}
              />
            )}

            {confirm ? (
              <button
                className="button-danger"
                type="button"
                disabled={pending}
                onClick={() =>
                  void run(async () => {
                    await deleteFolder(current.id)
                    setConfirm(false)
                    onChanged()
                    onDeleted()
                  })
                }
              >
                Точно удалить папку со всем содержимым
              </button>
            ) : (
              <button className="button-quiet" type="button" onClick={() => setConfirm(true)}>
                Удалить папку
              </button>
            )}
          </section>
        </>
      ) : (
        <p className="hint">Откройте папку, чтобы добавить в неё файлы и ссылки.</p>
      )}

      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}
    </>
  )
}

function FolderSettings({
  folder,
  folders,
  students,
  onChanged,
}: {
  folder: MaterialFolder
  folders: MaterialFolder[]
  students: Student[]
  onChanged(): void
}) {
  const { pending, error, run } = useSubmit()
  const [name, setName] = useState(folder.name)
  const [visibility, setVisibility] = useState<Visibility>(folder.visibility)
  const [picked, setPicked] = useState<number[]>(folder.student_ids)
  const [parent, setParent] = useState(folder.parent_id === null ? '' : String(folder.parent_id))

  // Нельзя перенести папку в саму себя или в свою подпапку: сервер проверит, здесь убираем очевидное.
  const targets = folders.filter((f) => f.id !== folder.id)

  return (
    <form
      className="stack"
      onSubmit={(event: FormEvent) => {
        event.preventDefault()

        void run(async () => {
          await updateFolder(folder.id, {
            name: name.trim(),
            visibility,
            student_ids: visibility === 'selected' ? picked : [],
            ...(parent === '' ? { to_root: true } : { parent_id: Number(parent) }),
          })
          onChanged()
        })
      }}
    >
      <TextField label="Название" value={name} onChange={setName} maxLength={100} required />

      <fieldset className="stack">
        <legend className="field-label">Кто видит папку</legend>
        {(['staff', 'all', 'selected'] as Visibility[]).map((value) => (
          <label className="row" key={value}>
            <input
              type="radio"
              name="visibility"
              checked={visibility === value}
              onChange={() => setVisibility(value)}
            />
            {ACCESS_LABEL[value]}
          </label>
        ))}
      </fieldset>

      {visibility === 'selected' && (
        <fieldset className="stack">
          <legend className="field-label">Ученики (их родители увидят папку)</legend>
          {students.length === 0 && <p className="hint">Сначала добавьте учеников.</p>}
          {students.map((student) => (
            <label className="row" key={student.id}>
              <input
                type="checkbox"
                checked={picked.includes(student.id)}
                onChange={(event) =>
                  setPicked(event.target.checked ? [...picked, student.id] : picked.filter((id) => id !== student.id))
                }
              />
              {studentName(student)}
            </label>
          ))}
        </fieldset>
      )}

      <div className="field">
        <label className="field-label" htmlFor="folder-parent">
          Где лежит папка
        </label>
        <select id="folder-parent" value={parent} onChange={(event) => setParent(event.target.value)}>
          <option value="">В корне</option>
          {targets.map((f) => (
            <option key={f.id} value={f.id}>
              {f.name}
            </option>
          ))}
        </select>
      </div>

      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}

      <button className="button" type="submit" disabled={pending || name.trim() === ''}>
        {pending ? 'Сохраняем…' : 'Сохранить настройки'}
      </button>
    </form>
  )
}
