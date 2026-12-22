import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react'
import { errorMessage, workspaceStore } from '../api/client'
import { createWorkspace, getMyWorkspaces, joinWorkspace } from '../api/workspaces'
import { isStaff } from '../roles'
import { LoadingScreen } from '../screens/LoadingScreen'
import type { Workspace } from '../types'
import { WorkspaceContext, type WorkspaceContextValue } from './WorkspaceContext'

const SAVED_KEY = 'tf_workspace'

function readSaved(): number | null {
  try {
    const value = Number(localStorage.getItem(SAVED_KEY))

    return Number.isInteger(value) && value > 0 ? value : null
  } catch {
    return null
  }
}

function save(id: number | null): void {
  try {
    if (id === null) {
      localStorage.removeItem(SAVED_KEY)
    } else {
      localStorage.setItem(SAVED_KEY, String(id))
    }
  } catch {
    // Выбор запомнится только до перезагрузки.
  }
}

/** Выбор: пожелание, потом сохранённое, потом первое пространство списка. */
function pick(items: Workspace[], preferred: number | null): Workspace | null {
  return items.find((item) => item.id === preferred) ?? items[0] ?? null
}

/** Загружает пространства человека и помнит, какое выбрано. Заголовок запросов ставится сразу при выборе. */
export function WorkspaceProvider({ children }: { children: ReactNode }) {
  const [workspaces, setWorkspaces] = useState<Workspace[] | null>(null)
  const [currentId, setCurrentId] = useState<number | null>(null)
  const [loadError, setLoadError] = useState<string | null>(null)

  const apply = useCallback((items: Workspace[], preferred: number | null) => {
    const chosen = pick(items, preferred)
    const id = chosen?.id ?? null

    // Сначала заголовок, потом состояние: дочерние экраны начнут запросы уже с нужным пространством.
    workspaceStore.set(id)
    save(id)
    setWorkspaces(items)
    setCurrentId(id)
  }, [])

  const reload = useCallback(
    async (preferId?: number) => {
      apply(await getMyWorkspaces(), preferId ?? currentId ?? readSaved())
    },
    [apply, currentId],
  )

  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let cancelled = false

    getMyWorkspaces()
      .then((items) => {
        if (!cancelled) apply(items, readSaved())
      })
      .catch((error: unknown) => {
        if (!cancelled) setLoadError(errorMessage(error))
      })

    return () => {
      cancelled = true
      workspaceStore.set(null)
    }
  }, [apply, attempt])

  const select = useCallback(
    (id: number) => {
      if (workspaces) apply(workspaces, id)
    },
    [apply, workspaces],
  )

  const create = useCallback(
    async (name: string) => {
      const created = await createWorkspace(name)

      await reload(created.id)
    },
    [reload],
  )

  const join = useCallback(
    async (slug: string) => {
      const joined = await joinWorkspace(slug)

      await reload(joined.id)
    },
    [reload],
  )

  const value = useMemo<WorkspaceContextValue | null>(() => {
    if (!workspaces) return null

    const current = workspaces.find((item) => item.id === currentId) ?? null
    const role = current?.role ?? null

    return {
      workspaces,
      current,
      role,
      isStaff: isStaff(role),
      isOwner: role === 'teacher',
      select,
      reload,
      create,
      join,
    }
  }, [workspaces, currentId, select, reload, create, join])

  if (loadError) {
    return (
      <main className="screen">
        <section className="card stack">
          <p className="alert" role="alert">
            {loadError}
          </p>
          <button
            className="button"
            type="button"
            onClick={() => {
              setLoadError(null)
              setAttempt((n) => n + 1)
            }}
          >
            Повторить
          </button>
        </section>
      </main>
    )
  }

  if (!value) return <LoadingScreen />

  return <WorkspaceContext.Provider value={value}>{children}</WorkspaceContext.Provider>
}
