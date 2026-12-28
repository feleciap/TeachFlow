import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react'
import {
  confirmEmailLink,
  finishRegistration,
  loginWithEmail,
  loginWithTelegram,
  logout,
  requestEmailLink,
  startRegistration,
} from '../api/auth'
import { errorMessage, setUnauthorizedHandler, tokenStore } from '../api/client'
import { getMe } from '../api/users'
import { getInitData, prepareWebApp } from '../telegram'
import type { RegisterData, User } from '../types'
import { AuthContext, type AuthContextValue, type AuthStatus } from './AuthContext'

// После выхода внутри Telegram не входим автоматически, пока человек сам не нажмёт «Войти через Telegram».
const SIGNED_OUT_KEY = 'tf_signed_out'

function wasSignedOut(): boolean {
  try {
    return sessionStorage.getItem(SIGNED_OUT_KEY) === '1'
  } catch {
    return false
  }
}

function setSignedOut(value: boolean): void {
  try {
    if (value) {
      sessionStorage.setItem(SIGNED_OUT_KEY, '1')
    } else {
      sessionStorage.removeItem(SIGNED_OUT_KEY)
    }
  } catch {
    // Без хранилища выход действует до перезагрузки.
  }
}

interface BootstrapResult {
  user: User | null
  telegramError: string | null
}

async function runBootstrap(): Promise<BootstrapResult> {
  prepareWebApp()

  const initData = getInitData()

  if (initData && !wasSignedOut()) {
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

  const signInWithTelegram = useCallback(async () => {
    await loginWithTelegram(getInitData())
    setSignedOut(false)
    setTelegramError(null)
    await loadUser()
  }, [loadUser])

  const startSignUp = useCallback((data: RegisterData) => startRegistration(data), [])

  const finishSignUp = useCallback(
    async (email: string, code: string) => {
      await finishRegistration(email, code)
      await loadUser()
    },
    [loadUser],
  )

  const requestEmail = useCallback((email: string, password: string) => requestEmailLink(email, password), [])

  const confirmEmail = useCallback(async (email: string, code: string) => {
    setUser(await confirmEmailLink(email, code))
  }, [])

  const signOut = useCallback(async () => {
    await logout()

    if (getInitData()) setSignedOut(true)

    setTelegramError(null)

    // Запомненный раздел и открытая страница ученика принадлежат прежнему аккаунту: забываем их.
    try {
      Object.keys(window.sessionStorage)
        .filter((key) => ['tf_tab', 'tf_home-view', 'tf_student-open', 'tf_materials-folder'].includes(key))
        .forEach((key) => window.sessionStorage.removeItem(key))
    } catch {
      // Хранилище недоступно: нечего чистить.
    }

    dropSession()
  }, [dropSession])

  const value = useMemo<AuthContextValue>(
    () => ({
      status,
      user,
      inTelegram,
      telegramError,
      signInWithEmail,
      signInWithTelegram,
      startSignUp,
      finishSignUp,
      requestEmail,
      confirmEmail,
      refreshUser: loadUser,
      signOut,
    }),
    [
      status,
      user,
      inTelegram,
      telegramError,
      signInWithEmail,
      signInWithTelegram,
      startSignUp,
      finishSignUp,
      requestEmail,
      confirmEmail,
      loadUser,
      signOut,
    ],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
