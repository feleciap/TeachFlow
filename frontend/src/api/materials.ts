import type { Materials, OnlineInfo } from '../types'
import { api, apiBlob } from './client'

export const getOnline = () => api<OnlineInfo>('/online')

export const saveOnline = (data: { online_link: string; board_link: string }) =>
  api<void>('/online', { method: 'PUT', body: data })

export const saveStudentOnline = (studentId: number, data: { online_link: string; board_link: string }) =>
  api<void>(`/students/${studentId}/online`, { method: 'PUT', body: data })

export const getMaterials = () => api<Materials>('/materials')

export interface FolderInput {
  name: string
  parent_id?: number | null
  visibility?: 'staff' | 'all' | 'selected'
  student_ids?: number[]
}

export const createFolder = (data: FolderInput) =>
  api<void>('/materials/folders', { method: 'POST', body: data })

export const updateFolder = (
  id: number,
  data: Partial<FolderInput> & { to_root?: boolean },
) => api<void>(`/materials/folders/${id}`, { method: 'PATCH', body: data })

export const deleteFolder = (id: number) => api<void>(`/materials/folders/${id}`, { method: 'DELETE' })

export const addLink = (folderId: number, data: { title: string; url: string }) =>
  api<void>(`/materials/folders/${folderId}/links`, { method: 'POST', body: data })

export const uploadFile = (folderId: number, file: File) =>
  api<void>(`/materials/folders/${folderId}/files?name=${encodeURIComponent(file.name)}`, {
    method: 'POST',
    raw: file,
  })

export const updateItem = (id: number, data: { title?: string; folder_id?: number }) =>
  api<void>(`/materials/items/${id}`, { method: 'PATCH', body: data })

export const deleteItem = (id: number) => api<void>(`/materials/items/${id}`, { method: 'DELETE' })

/** Скачивает файл и сохраняет его через браузер. */
export async function downloadItem(id: number, fileName: string): Promise<void> {
  const blob = await apiBlob(`/materials/items/${id}/file`)
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')

  link.href = url
  link.download = fileName
  document.body.appendChild(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(url)
}
