import { API_URL } from '../config'
import { translate, translateIfKnown } from '../i18n/core'
import type { TokenPair } from '../types'

const ACCESS_KEY = 'tf_access_token'
const REFRESH_KEY = 'tf_refresh_token'

function readStorage(key: string): string | null {
  try {
    return localStorage.getItem(key)
  } catch {
    return null
  }
}

function writeStorage(key: string, value: string | null): void {
  try {
    if (value === null) {
      localStorage.removeItem(key)
    } else {
      localStorage.setItem(key, value)
    }
  } catch {
    // Хранилище может быть недоступно (приватный режим): сессия живёт до перезагрузки.
  }
}

// Копия в памяти нужна на случай, если localStorage недоступен.
let memoryAccess: string | null = null
let memoryRefresh: string | null = null

export const tokenStore = {
  getAccess: () => memoryAccess ?? readStorage(ACCESS_KEY),
  getRefresh: () => memoryRefresh ?? readStorage(REFRESH_KEY),
  hasSession: () => (memoryRefresh ?? readStorage(REFRESH_KEY)) !== null,
  set(pair: TokenPair): void {
    memoryAccess = pair.access_token
    memoryRefresh = pair.refresh_token
    writeStorage(ACCESS_KEY, pair.access_token)
    writeStorage(REFRESH_KEY, pair.refresh_token)
  },
  clear(): void {
    memoryAccess = null
    memoryRefresh = null
    writeStorage(ACCESS_KEY, null)
    writeStorage(REFRESH_KEY, null)
  },
}

let workspaceId: number | null = null

/** Какое пространство выбрано: уходит в заголовке X-Workspace-Id с каждым запросом. */
export const workspaceStore = {
  get: () => workspaceId,
  set(id: number | null): void {
    workspaceId = id
  },
}

export class ApiError extends Error {
  status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

export function errorMessage(error: unknown): string {
  return error instanceof ApiError ? error.message : translate('common.generic')
}

async function toApiError(response: Response): Promise<ApiError> {
  let detail: unknown

  try {
    detail = (await response.json())?.detail
  } catch {
    detail = undefined
  }

  const known = typeof detail === 'string' ? translateIfKnown(`err:${detail}`) : null

  if (known) {
    return new ApiError(response.status, known)
  }

  if (response.status === 422) {
    return new ApiError(response.status, translate('common.checkData'))
  }

  return new ApiError(response.status, translate('common.generic'))
}

interface RequestOptions {
  method?: string
  body?: unknown
  /** Файл как есть (загрузка материалов). */
  raw?: Blob
  /** false для запросов без токена (вход, регистрация, обновление токена). */
  auth?: boolean
}

async function send(
  path: string,
  { method = 'GET', body, raw, auth = true }: RequestOptions,
): Promise<Response> {
  const headers: Record<string, string> = {}
  const token = tokenStore.getAccess()

  if (raw !== undefined) {
    headers['Content-Type'] = 'application/octet-stream'
  } else if (body !== undefined) {
    headers['Content-Type'] = 'application/json'
  }

  if (auth && token) {
    headers.Authorization = `Bearer ${token}`
  }

  if (auth && workspaceId !== null) {
    headers['X-Workspace-Id'] = String(workspaceId)
  }

  try {
    return await fetch(`${API_URL}${path}`, {
      method,
      headers,
      body: raw ?? (body === undefined ? undefined : JSON.stringify(body)),
    })
  } catch {
    throw new ApiError(0, 'Нет связи с сервером. Проверьте интернет')
  }
}

async function doRefresh(): Promise<boolean> {
  const refreshToken = tokenStore.getRefresh()

  if (!refreshToken) {
    return false
  }

  try {
    const response = await send('/auth/refresh', {
      method: 'POST',
      body: { refresh_token: refreshToken },
      auth: false,
    })

    if (!response.ok) {
      // Только явный отказ сервера означает, что сессия кончилась.
      if (response.status === 401) {
        tokenStore.clear()
      }
      return false
    }

    tokenStore.set((await response.json()) as TokenPair)
    return true
  } catch {
    return false
  }
}

// Если несколько запросов одновременно получили 401, токен обновляем один раз:
// refresh-токен одноразовый, второй параллельный запрос был бы отклонён.
let refreshInFlight: Promise<boolean> | null = null

function refreshSession(): Promise<boolean> {
  refreshInFlight ??= doRefresh().finally(() => {
    refreshInFlight = null
  })

  return refreshInFlight
}

let onUnauthorized: (() => void) | null = null

/** Вызывается, когда сессия окончательно потеряна и нужно показать экран входа. */
export function setUnauthorizedHandler(handler: (() => void) | null): void {
  onUnauthorized = handler
}

async function request(path: string, options: RequestOptions): Promise<Response> {
  let response = await send(path, options)

  if (response.status === 401 && options.auth !== false) {
    if (await refreshSession()) {
      response = await send(path, options)
    }

    if (response.status === 401) {
      onUnauthorized?.()
    }
  }

  if (!response.ok) {
    throw await toApiError(response)
  }

  return response
}

export async function api<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const response = await request(path, options)

  if (response.status === 204) {
    return undefined as T
  }

  return (await response.json()) as T
}

/** Скачать файл с проверкой доступа: обычной ссылке токен не передать. */
export async function apiBlob(path: string): Promise<Blob> {
  return (await request(path, {})).blob()
}
