import type { Role, User } from './types'

const LABELS: Record<Role, string> = {
  teacher: 'Учитель',
  assistant: 'Помощник',
  parent: 'Родитель',
}

export function roleLabel(role: Role): string {
  return LABELS[role]
}

export function isStaff(user: User | null): boolean {
  return user?.role === 'teacher' || user?.role === 'assistant'
}

export function studentName(student: { first_name: string; last_name: string | null }): string {
  return [student.first_name, student.last_name].filter(Boolean).join(' ')
}
