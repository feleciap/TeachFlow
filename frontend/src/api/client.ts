import { API_URL } from '../config'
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

export class ApiError extends Error {
  status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

const GENERIC_ERROR = 'Что-то пошло не так. Попробуйте ещё раз'

const DETAIL_MESSAGES: Record<string, string> = {
  'Wrong email or password': 'Неверная почта или пароль',
  'Email already registered': 'Эта почта уже зарегистрирована. Войдите в аккаунт',
  'Email already set for this account': 'К этому аккаунту уже привязана почта',
  'Too many attempts. Try again later': 'Слишком много попыток. Попробуйте позже',
  'Code already sent. Wait a minute': 'Код уже отправлен. Подождите минуту и запросите новый',
  'Invalid or expired code': 'Код неверный или устарел',
  'Registration expired. Start again': 'Время подтверждения истекло. Начните регистрацию заново',
  'Invalid Telegram data': 'Telegram не подтвердил вход. Откройте приложение из бота ещё раз',
  'Not enough permissions': 'Это действие недоступно для вашей роли',
  'Student not found': 'Ученик не найден',
  'Student is not linked': 'Этот ученик не привязан к вашему аккаунту',
  'Student already has a lesson at this time': 'У ученика уже есть занятие в это время',
  'Link not found': 'Связь не найдена',
  'Request not found': 'Запрос не найден или уже обработан',
  'Too many open requests': 'Слишком много запросов ждут ответа учителя',
  'Already linked': 'Этот родитель уже привязан к ученику',
  'Request has no name': 'В запросе нет имени ребёнка',
  'Invite not found or expired': 'Приглашение недействительно или устарело',
  'Only parents can use this invite': 'Это приглашение для родителей',
  'Assistant not found': 'Помощник не найден',
  'Lesson already started': 'Занятие уже началось',
  'Too far ahead': 'На такую дату пока нельзя записаться',
  'Lesson not found': 'Занятие не найдено',
  'Lesson cancelled': 'Занятие отменено',
  'Lesson is full': 'На это занятие мест больше нет',
  'Already booked': 'Этот ученик уже записан на это занятие',
  'Too many pending bookings': 'Слишком много записей ждут подтверждения. Дождитесь ответа учителя',
  'Status change not allowed': 'Сейчас нельзя изменить статус этой записи',
  'Booking not found': 'Запись не найдена',
  'Invalid slot': 'Проверьте время: начало раньше конца, мест от 1 до 30',
  'Slots overlap': 'Занятия в этот день пересекаются по времени',
  'Lesson already exists': 'Занятие в это время уже есть',
  'Capacity below booked seats': 'Мест не может быть меньше, чем уже записано',
  'Day has bookings': 'В этот день есть записи. Сначала отмените занятия',
  'Day off': 'В этот день выходной',
  'Invalid date range': 'Некорректный период',
  'Homework not found': 'Задание не найдено',
  'Student is not in this lesson': 'Этот ученик не записан на занятие',
  'Lesson has no students': 'На занятие пока никто не записан',
  'Message not found': 'Сообщение не найдено',
}

export function errorMessage(error: unknown): string {
  return error instanceof ApiError ? error.message : GENERIC_ERROR
}

async function toApiError(response: Response): Promise<ApiError> {
  let detail: unknown

  try {
    detail = (await response.json())?.detail
  } catch {
    detail = undefined
  }

  if (typeof detail === 'string' && DETAIL_MESSAGES[detail]) {
    return new ApiError(response.status, DETAIL_MESSAGES[detail])
  }

  if (response.status === 422) {
    return new ApiError(response.status, 'Проверьте введённые данные')
  }

  return new ApiError(response.status, GENERIC_ERROR)
}

interface RequestOptions {
  method?: string
  body?: unknown
  /** false для запросов без токена (вход, регистрация, обновление токена). */
  auth?: boolean
}

async function send(
  path: string,
  { method = 'GET', body, auth = true }: RequestOptions,
): Promise<Response> {
  const headers: Record<string, string> = {}
  const token = tokenStore.getAccess()

  if (body !== undefined) {
    headers['Content-Type'] = 'application/json'
  }

  if (auth && token) {
    headers.Authorization = `Bearer ${token}`
  }

  try {
    return await fetch(`${API_URL}${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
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

export async function api<T>(path: string, options: RequestOptions = {}): Promise<T> {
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

  if (response.status === 204) {
    return undefined as T
  }

  return (await response.json()) as T
}
