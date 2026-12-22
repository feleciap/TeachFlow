import { createContext } from 'react'
import type { Role, Workspace } from '../types'

export interface WorkspaceContextValue {
  workspaces: Workspace[]
  /** Выбранное пространство. null: человек пока ни в одном не состоит. */
  current: Workspace | null
  role: Role | null
  isStaff: boolean
  isOwner: boolean
  select(id: number): void
  /** Перечитать список. preferId: сразу выбрать это пространство (после вступления или создания). */
  reload(preferId?: number): Promise<void>
  create(name: string): Promise<void>
  join(slug: string): Promise<void>
}

export const WorkspaceContext = createContext<WorkspaceContextValue | null>(null)
