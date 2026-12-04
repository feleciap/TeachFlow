import type { RegisterData, TokenPair, User } from '../types'
import { api, tokenStore } from './client'

async function saveTokens(request: Promise<TokenPair>): Promise<void> {
  tokenStore.set(await request)
}

export function loginWithTelegram(initData: string): Promise<void> {
  return saveTokens(
    api<TokenPair>('/auth/telegram', {
      method: 'POST',
      body: { init_data: initData },
      auth: false,
    }),
  )
}

export function loginWithEmail(email: string, password: string): Promise<void> {
  return saveTokens(
    api<TokenPair>('/auth/email/login', {
      method: 'POST',
      body: { email, password },
      auth: false,
    }),
  )
}

/** Шаг 1: на почту уходит код. Аккаунт ещё не создан. */
export function startRegistration(data: RegisterData): Promise<void> {
  return api('/auth/email/register', { method: 'POST', body: data, auth: false })
}

/** Шаг 2: верный код создаёт аккаунт и выдаёт токены. */
export function finishRegistration(email: string, code: string): Promise<void> {
  return saveTokens(
    api<TokenPair>('/auth/email/register/verify', {
      method: 'POST',
      body: { email, code },
      auth: false,
    }),
  )
}

export function resendRegistrationCode(email: string): Promise<void> {
  return api('/auth/email/resend', { method: 'POST', body: { email }, auth: false })
}

export function requestEmailLink(email: string, password: string): Promise<void> {
  return api('/auth/email/link', { method: 'POST', body: { email, password } })
}

export function confirmEmailLink(email: string, code: string): Promise<User> {
  return api<User>('/auth/email/link/verify', { method: 'POST', body: { email, code } })
}

export function forgotPassword(email: string): Promise<void> {
  return api('/auth/password/forgot', { method: 'POST', body: { email }, auth: false })
}

export function resetPassword(email: string, code: string, newPassword: string): Promise<void> {
  return api('/auth/password/reset', {
    method: 'POST',
    body: { email, code, new_password: newPassword },
    auth: false,
  })
}

export async function logout(): Promise<void> {
  const refreshToken = tokenStore.getRefresh()

  if (refreshToken) {
    try {
      await api('/auth/logout', {
        method: 'POST',
        body: { refresh_token: refreshToken },
        auth: false,
      })
    } catch {
      // Выходим локально, даже если сервер недоступен.
    }
  }

  tokenStore.clear()
}
