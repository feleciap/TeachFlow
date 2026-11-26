import { createContext } from 'react'
import type { RegisterData, Role, User } from '../types'

export type AuthStatus = 'loading' | 'anonymous' | 'authenticated'

export interface AuthContextValue {
  status: AuthStatus
  user: User | null
  /** Открыто ли приложение внутри Telegram. */
  inTelegram: boolean
  /** Почему не получилось войти через Telegram (если пробовали). */
  telegramError: string | null
  signInWithEmail(email: string, password: string): Promise<void>
  signUpWithEmail(data: RegisterData): Promise<void>
  chooseRole(role: Role): Promise<void>
  addEmail(email: string, password: string): Promise<void>
  signOut(): Promise<void>
}

export const AuthContext = createContext<AuthContextValue | null>(null)
