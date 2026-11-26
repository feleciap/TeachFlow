import type { Role } from './types'

export interface RoleInfo {
  value: Role
  label: string
  description: string
}

export const ROLES: RoleInfo[] = [
  { value: 'teacher', label: 'Учитель', description: 'Ведёт уроки и учеников' },
  { value: 'student', label: 'Ученик', description: 'Занимается и сдаёт задания' },
  { value: 'parent', label: 'Родитель', description: 'Следит за занятиями ребёнка' },
]

export function roleLabel(role: Role): string {
  return ROLES.find((item) => item.value === role)?.label ?? role
}
