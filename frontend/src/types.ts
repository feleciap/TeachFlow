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
