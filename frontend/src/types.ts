export type Role = 'teacher' | 'assistant' | 'parent'

export interface User {
  id: number
  telegram_id: number | null
  email: string | null
  username: string | null
  first_name: string | null
  last_name: string | null
  role: Role
}

export interface StudentBrief {
  id: number
  first_name: string
  last_name: string | null
}

export interface ParentBrief {
  link_id: number
  id: number
  name: string
  contact: string | null
}

export interface Student extends StudentBrief {
  birth_year: number | null
  staff_note: string | null
  archived: boolean
  parents: ParentBrief[]
}

export interface ParentRequest {
  id: number
  parent: ParentBrief
  requested_name: string | null
  created_at: string
}

export interface MyRequest {
  id: number
  requested_name: string | null
  status: 'pending' | 'rejected' | 'approved'
}

export interface MyStudents {
  students: StudentBrief[]
  requests: MyRequest[]
}

export interface Invite {
  token: string
  kind: 'assistant' | 'parent'
  expires_at: string
  bot_link: string | null
  web_link: string | null
}

export interface InvitePreview {
  kind: 'assistant' | 'parent'
  student_name: string | null
}

export interface TeamMember {
  id: number
  name: string
  contact: string | null
  role: Role
}

export type BookingStatus = 'pending' | 'confirmed' | 'declined' | 'cancelled' | 'completed'

export interface Booking {
  id: number
  status: BookingStatus
  /** Местное время учителя без часового пояса: 2026-12-03T16:00:00 */
  start: string
  end: string
  lesson_title: string | null
  student: StudentBrief
  note: string | null
  /** Кто записал. Приходит только сотрудникам. */
  booked_by: string | null
}

export interface PublicSlot {
  start: string
  end: string
  capacity: number
  seats_left: number
  title: string | null
}

export interface Availability {
  days: { date: string; slots: PublicSlot[] }[]
}

export interface Lesson {
  start: string
  end: string
  capacity: number
  seats_left: number
  title: string | null
  source: 'template' | 'manual'
  cancelled: boolean
  bookings: Booking[]
}

export interface SlotTemplate {
  /** 0 = понедельник */
  weekday: number
  start: string
  end: string
  capacity: number
  title: string | null
}

export interface DayOff {
  day: string
  note: string | null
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
}

export interface Recipient {
  student: StudentBrief
  done: boolean
}

/** Задание глазами сотрудника. student = null: всей группе занятия. */
export interface HomeworkStaff {
  id: number
  lesson_start: string
  lesson_end: string
  lesson_title: string | null
  text: string
  due_date: string | null
  student: StudentBrief | null
  recipients: Recipient[]
}

/** Задание глазами родителя: одна строка на ребёнка. */
export interface HomeworkParent {
  id: number
  lesson_start: string
  lesson_title: string | null
  text: string
  due_date: string | null
  student: StudentBrief
  done: boolean
}

export interface Message {
  id: number
  text: string
  /** Время по UTC без указания пояса: 2026-12-03T07:25:00 */
  created_at: string
  author_name: string
  author_role: Role
  mine: boolean
}
