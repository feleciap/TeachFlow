export type Role = 'teacher' | 'student' | 'parent'

export interface User {
  id: number
  telegram_id: number | null
  email: string | null
  username: string | null
  first_name: string | null
  last_name: string | null
  role: Role | null
}

export interface Child {
  id: number
  first_name: string
  birth_year: number | null
  note: string | null
}

export type BookingStatus = 'pending' | 'confirmed' | 'declined' | 'cancelled' | 'completed'

export interface Booking {
  id: number
  /** Местное время учителя без часового пояса: 2026-12-03T16:00:00 */
  start: string
  end: string
  status: BookingStatus
  note: string | null
  client_name: string
  /** Контакты приходят только учителю. */
  client_contact: string | null
  child_id: number | null
  child_name: string | null
}

export interface Availability {
  lesson_minutes: number
  days: { date: string; slots: string[] }[]
}

export interface WorkingHoursItem {
  /** 0 = понедельник */
  weekday: number
  start: string
  end: string
}

export interface WorkingHours {
  lesson_minutes: number
  items: WorkingHoursItem[]
}

export interface TokenPair {
  access_token: string
  refresh_token: string
  token_type: string
}

export interface RegisterData {
  email: string
  password: string
  first_name: string
  last_name?: string
  role: Role
}
