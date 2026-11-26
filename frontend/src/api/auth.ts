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

export function registerWithEmail(data: RegisterData): Promise<void> {
  return saveTokens(
    api<TokenPair>('/auth/email/register', {
      method: 'POST',
      body: data,
      auth: false,
    }),
  )
}

export function linkEmail(email: string, password: string): Promise<User> {
  return api<User>('/auth/email/link', {
    method: 'POST',
    body: { email, password },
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
