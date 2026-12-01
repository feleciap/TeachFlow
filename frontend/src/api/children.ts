import type { Child } from '../types'
import { api } from './client'

export function listChildren(): Promise<Child[]> {
  return api<Child[]>('/children')
}

export function createChild(data: {
  first_name: string
  birth_year?: number
  note?: string
}): Promise<Child> {
  return api<Child>('/children', { method: 'POST', body: data })
}

export function deleteChild(id: number): Promise<void> {
  return api<void>(`/children/${id}`, { method: 'DELETE' })
}
