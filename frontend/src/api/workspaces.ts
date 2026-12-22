import type { PublicWorkspace, TeachingFormat, Workspace } from '../types'
import { api } from './client'

export const getMyWorkspaces = () => api<Workspace[]>('/workspaces/mine')

export const createWorkspace = (name: string) =>
  api<Workspace>('/workspaces', { method: 'POST', body: { name } })

export const joinWorkspace = (slug: string) =>
  api<Workspace>('/workspaces/join', { method: 'POST', body: { slug } })

/** Без входа: страница учителя показывает его название. */
export const getPublicWorkspace = (slug: string) =>
  api<PublicWorkspace>(`/public/${encodeURIComponent(slug)}/workspace`, { auth: false })

/** Страница учителя (владелец). Передали null: поле очищается. Не передали: не меняется. */
export const updateWorkspace = (data: {
  name?: string
  slug?: string
  about?: string | null
  lesson_price?: number | null
  city?: string | null
  teaching_format?: TeachingFormat | null
  contact_phone?: string | null
  contact_telegram?: string | null
  contact_whatsapp?: string | null
  photo?: string | null
}) => api<Workspace>('/workspaces/current', { method: 'PATCH', body: data })
