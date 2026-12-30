export type Role = 'teacher' | 'assistant' | 'parent'

export interface User {
  id: number
  telegram_id: number | null
  email: string | null
  username: string | null
  first_name: string | null
  last_name: string | null
}

/** Пространство одного учителя глазами человека, который в нём состоит. */
export interface Workspace {
  id: number
  name: string
  slug: string
  /** Роль человека именно в этом пространстве. */
  role: Role
  plan: 'trial' | 'active' | 'expired'
  trial_ends_at: string | null
  /** Общие ссылки для родителей. Приходят только учителю и помощнику. */
  bot_link: string | null
  web_link: string | null
  about: string | null
  /** Цена одного занятия, ₽ */
  lesson_price: number | null
  city: string | null
  teaching_format: TeachingFormat | null
  contact_phone: string | null
  contact_telegram: string | null
  contact_whatsapp: string | null
  /** Фото (data URL). Приходит только сотрудникам. */
  photo: string | null
}

export type TeachingFormat = 'in_person' | 'online' | 'both'

export interface PublicWorkspace {
  name: string
  about: string | null
  lesson_price: number | null
  city: string | null
  teaching_format: TeachingFormat | null
  contact_phone: string | null
  contact_telegram: string | null
  contact_whatsapp: string | null
  photo: string | null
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
  /** parent: родитель, child: сам ребёнок. */
  relation: 'parent' | 'child'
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
  child_only: boolean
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
  workspace_name: string
  relation: 'parent' | 'child'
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
  /** Цена занятия, ₽ (null: цена не задана) */
  price: number | null
  paid: boolean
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
  /** Фото выполненной работы от родителя. */
  answer_photos: string[]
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
  photos: string[]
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
  photos: string[]
  answer_photos: string[]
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

export interface StudentHomework {
  id: number
  lesson_start: string
  lesson_title: string | null
  text: string
  due_date: string | null
  done: boolean
  photos: string[]
  answer_photos: string[]
  /** true: задание всей группе, false: лично ученику */
  group: boolean
}

export interface StudentOverview {
  student: StudentBrief
  birth_year: number | null
  /** Только для сотрудников */
  staff_note: string | null
  lessons: Booking[]
  homework: StudentHomework[]
  unpaid_total: number
  unpaid_count: number
  /** Начислено за прошедшие занятия, внесено, долг и аванс. */
  charged: number
  paid_total: number
  debt: number
  credit: number
  payments: PaymentRecord[]
  package: PackageSummary
  /** true: ребёнок, деньги скрыты. */
  limited: boolean
}

export interface PackageRecord {
  id: number
  lessons: number
  starts_on: string
  note: string | null
  created_at: string
}

/** Остаток занятий по абонементам. has_package=false: абонемента нет. */
export interface PackageSummary {
  has_package: boolean
  total: number
  used: number
  planned: number
  left: number
  overdrawn: number
  packages: PackageRecord[]
}

export interface PaymentRecord {
  id: number
  amount: number
  note: string | null
  created_at: string
}

/** Постоянное время ученика: каждую неделю в этот день и час. */
export interface Enrollment {
  id: number
  student_id: number
  /** 0 = понедельник */
  weekday: number
  start: string
  end: string | null
  /** Последний день действия; null: без срока. */
  until: string | null
}

export interface Review {
  id: number
  kind: 'parent' | 'external'
  author_name: string
  rating: number | null
  text: string | null
  source: string | null
  link: string | null
  photos: string[]
  hidden: boolean
  created_at: string
}

export interface Reviews {
  average: number | null
  count: number
  items: Review[]
}

export interface OnlineInfo {
  online_link: string | null
  board_link: string | null
  students: { student_id: number; name: string; online_link: string | null; board_link: string | null }[]
}

export type Visibility = 'staff' | 'all' | 'selected'

export interface MaterialItem {
  id: number
  folder_id: number
  kind: 'link' | 'file'
  title: string
  url: string | null
  file_name: string | null
  size: number | null
  created_at: string
}

export interface MaterialFolder {
  id: number
  parent_id: number | null
  name: string
  visibility: Visibility
  student_ids: number[]
  items: MaterialItem[]
}

export interface Materials {
  folders: MaterialFolder[]
  used_bytes: number | null
  limit_bytes: number | null
}
