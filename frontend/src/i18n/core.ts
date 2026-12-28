import { en, ru, type Key } from './dictionaries'

export type Lang = 'ru' | 'en'

const STORAGE_KEY = 'tf_lang'
const DICTIONARIES: Record<Lang, Record<string, string>> = { ru, en }

/** Направление письма: для арабского и других языков справа налево здесь будет 'rtl'. */
function directionOf(lang: Lang): 'ltr' | 'rtl' {
  return (lang as string) === 'ar' ? 'rtl' : 'ltr'
}

function detect(): Lang {
  try {
    const saved = localStorage.getItem(STORAGE_KEY)

    if (saved === 'ru' || saved === 'en') return saved
  } catch {
    // Хранилище недоступно: определяем по языку браузера.
  }

  return navigator.language.toLowerCase().startsWith('ru') ? 'ru' : 'en'
}

let current: Lang = detect()
const listeners = new Set<() => void>()

document.documentElement.lang = current
document.documentElement.dir = directionOf(current)

export const getLang = (): Lang => current

export function setLang(next: Lang): void {
  if (next === current) return

  current = next
  document.documentElement.lang = next
  document.documentElement.dir = directionOf(next)

  try {
    localStorage.setItem(STORAGE_KEY, next)
  } catch {
    // Язык останется до перезагрузки.
  }

  listeners.forEach((listener) => listener())
}

export function subscribe(listener: () => void): () => void {
  listeners.add(listener)

  return () => {
    listeners.delete(listener)
  }
}

function fill(text: string, params?: Record<string, string | number>): string {
  if (!params) return text

  return text.replace(/\{(\w+)\}/g, (_, name: string) => String(params[name] ?? ''))
}

export function translate(key: Key, params?: Record<string, string | number>): string {
  return fill(DICTIONARIES[current][key] ?? DICTIONARIES.ru[key] ?? key, params)
}

/** Для ключей, которых может не быть (тексты ошибок сервера). */
export function translateIfKnown(key: string): string | null {
  const text = DICTIONARIES[current][key]

  return text === undefined ? null : text
}

/** Язык для Intl: даты, месяцы, числа. */
export const intlLocale = (): string => (current === 'ru' ? 'ru-RU' : 'en-GB')
