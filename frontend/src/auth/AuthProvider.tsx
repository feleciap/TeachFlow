import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react'
import {
  linkEmail,
  loginWithEmail,
  loginWithTelegram,
  logout,
  registerWithEmail,
} from '../api/auth'
import { errorMessage, setUnauthorizedHandler, tokenStore } from '../api/client'
import { getMe, setMyRole } from '../api/users'
import { getInitData, prepareWebApp } from '../telegram'
import type { RegisterData, Role, User } from '../types'
import { AuthContext, type AuthContextValue, type AuthStatus } from './AuthContext'

interface BootstrapResult {
  user: User | null
  telegramError: string | null
}

async function runBootstrap(): Promise<BootstrapResult> {
  prepareWebApp()

  const initData = getInitData()

  if (initData) {
    // Внутри Telegram личность определяет подписанный initData,
    // а не токены, оставшиеся в браузере от другого аккаунта.
    try {
      await loginWithTelegram(initData)
    } catch (error) {
      return { user: null, telegramError: errorMessage(error) }
    }
  } else if (!tokenStore.hasSession()) {
    return { user: null, telegramError: null }
  }

  try {
    return { user: await getMe(), telegramError: null }
  } catch {
    tokenStore.clear()
    return { user: null, telegramError: null }
  }
}

// В dev-режиме React запускает эффекты дважды. Первый вход через Telegram
// должен выполниться один раз, иначе два запроса создадут пользователя дважды.
let bootstrapPromise: Promise<BootstrapResult> | null = null

function bootstrap(): Promise<BootstrapResult> {
  bootstrapPromise ??= runBootstrap()
  return bootstrapPromise
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [status, setStatus] = useState<AuthStatus>('loading')
  const [user, setUser] = useState<User | null>(null)
  const [telegramError, setTelegramError] = useState<string | null>(null)

  const inTelegram = getInitData() !== ''

  const dropSession = useCallback(() => {
    tokenStore.clear()
    setUser(null)
    setStatus('anonymous')
  }, [])

  const loadUser = useCallback(async () => {
    setUser(await getMe())
    setStatus('authenticated')
  }, [])

  useEffect(() => {
    let cancelled = false

    bootstrap().then((result) => {
      if (cancelled) return

      setTelegramError(result.telegramError)
      setUser(result.user)
      setStatus(result.user ? 'authenticated' : 'anonymous')
    })

    setUnauthorizedHandler(dropSession)

    return () => {
      cancelled = true
      setUnauthorizedHandler(null)
    }
  }, [dropSession])

  const signInWithEmail = useCallback(
    async (email: string, password: string) => {
      await loginWithEmail(email, password)
      await loadUser()
    },
    [loadUser],
  )

  const signUpWithEmail = useCallback(
    async (data: RegisterData) => {
      await registerWithEmail(data)
      await loadUser()
    },
    [loadUser],
  )

  const chooseRole = useCallback(async (role: Role) => {
    setUser(await setMyRole(role))
  }, [])

  const addEmail = useCallback(async (email: string, password: string) => {
    setUser(await linkEmail(email, password))
  }, [])

  const signOut = useCallback(async () => {
    await logout()
    dropSession()
  }, [dropSession])

  const value = useMemo<AuthContextValue>(
    () => ({
      status,
      user,
      inTelegram,
      telegramError,
      signInWithEmail,
      signUpWithEmail,
      chooseRole,
      addEmail,
      signOut,
    }),
    [
      status,
      user,
      inTelegram,
      telegramError,
      signInWithEmail,
      signUpWithEmail,
      chooseRole,
      addEmail,
      signOut,
    ],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
