import { createContext } from 'react'
import type { RegisterData, User } from '../types'

export type AuthStatus = 'loading' | 'anonymous' | 'authenticated'

export interface AuthContextValue {
  status: AuthStatus
  user: User | null
  /** Открыто ли приложение внутри Telegram. */
  inTelegram: boolean
  /** Почему не получилось войти через Telegram (если пробовали). */
  telegramError: string | null
  signInWithEmail(email: string, password: string): Promise<void>
  signInWithTelegram(): Promise<void>
  /** Шаг 1 регистрации: отправляет код на почту. */
  startSignUp(data: RegisterData): Promise<void>
  /** Шаг 2: код из письма создаёт аккаунт и выполняет вход. */
  finishSignUp(email: string, code: string): Promise<void>
  /** Привязка почты к Telegram-аккаунту: код отправляется на почту, затем подтверждается. */
  requestEmail(email: string, password: string): Promise<void>
  confirmEmail(email: string, code: string): Promise<void>
  /** Перечитать профиль (например, после принятия приглашения, меняющего роль). */
  refreshUser(): Promise<void>
  signOut(): Promise<void>
}

export const AuthContext = createContext<AuthContextValue | null>(null)
