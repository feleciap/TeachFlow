import { intlLocale, translate } from './i18n/core'
import type { BookingStatus, Role } from './types'

export function roleLabel(role: Role): string {
  return translate(`role.${role}`)
}

export function isStaff(role: Role | null | undefined): boolean {
  return role === 'teacher' || role === 'assistant'
}

export function studentName(student: { first_name: string; last_name: string | null }): string {
  return [student.first_name, student.last_name].filter(Boolean).join(' ')
}

/** «1 500 ₽» */
export function formatMoney(value: number): string {
  return `${new Intl.NumberFormat(intlLocale()).format(value)} ₽`
}

export function bookingStatusLabel(status: BookingStatus): string {
  return translate(`status.${status}`)
}
