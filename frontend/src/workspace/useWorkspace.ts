import { useContext } from 'react'
import { WorkspaceContext, type WorkspaceContextValue } from './WorkspaceContext'

export function useWorkspace(): WorkspaceContextValue {
  const context = useContext(WorkspaceContext)

  if (!context) {
    throw new Error('useWorkspace нужно вызывать внутри <WorkspaceProvider>')
  }

  return context
}

/** Для экранов, которые работают и без входа (там пространства нет). */
export function useOptionalWorkspace(): WorkspaceContextValue | null {
  return useContext(WorkspaceContext)
}
