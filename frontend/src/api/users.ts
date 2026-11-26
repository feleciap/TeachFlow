import type { Role, User } from '../types'
import { api } from './client'

export function getMe(): Promise<User> {
  return api<User>('/users/me')
}

export function setMyRole(role: Role): Promise<User> {
  return api<User>('/users/me/role', {
    method: 'PATCH',
    body: { role },
  })
}
