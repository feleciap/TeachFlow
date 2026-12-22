import { intlLocale } from './i18n/core'

// Все даты в приложении строки вида 2026-12-03 (день) и 2026-12-03T16:00:00 (время).
// Это местное время учителя. Через Date мы их не переводим, чтобы часовой пояс
// устройства не сдвигал занятия.

function capitalizeWord(text: string): string {
  return text.charAt(0).toUpperCase() + text.slice(1)
}

// 1 января 2024 был понедельником: от него берём названия дней недели на нужном языке.
function weekdayNames(style: 'short' | 'long'): string[] {
  const format = new Intl.DateTimeFormat(intlLocale(), { weekday: style })

  return Array.from({ length: 7 }, (_, index) => capitalizeWord(format.format(new Date(2024, 0, 1 + index))))
}

/** Пн, Вт… или Mon, Tue… Начало недели: понедельник. */
export const weekdaysShort = (): string[] => weekdayNames('short')

export const weekdaysFull = (): string[] => weekdayNames('long')

function pad(value: number): string {
  return String(value).padStart(2, '0')
}

export function toDateKey(date: Date): string {
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
}

export function fromDateKey(key: string): Date {
  const [year, month, day] = key.split('-').map(Number)

  return new Date(year, month - 1, day)
}

export function monthRange(year: number, month: number): { from: string; to: string } {
  return {
    from: toDateKey(new Date(year, month, 1)),
    to: toDateKey(new Date(year, month + 1, 0)),
  }
}

export function dateOf(dateTime: string): string {
  return dateTime.slice(0, 10)
}

export function timeOf(dateTime: string): string {
  return dateTime.slice(11, 16)
}

export function toStartValue(day: string, time: string): string {
  return `${day}T${time}:00`
}

function capitalize(text: string): string {
  return text.charAt(0).toUpperCase() + text.slice(1)
}

export function formatMonth(year: number, month: number): string {
  return capitalize(
    new Intl.DateTimeFormat(intlLocale(), { month: 'long', year: 'numeric' }).format(
      new Date(year, month, 1),
    ),
  )
}

export function formatDay(key: string): string {
  return capitalize(
    new Intl.DateTimeFormat(intlLocale(), {
      weekday: 'long',
      day: 'numeric',
      month: 'long',
    }).format(fromDateKey(key)),
  )
}

/** Время с сервера (UTC без указания пояса) в местном времени устройства: «3 декабря, 10:25». */
export function formatUtcDateTime(value: string): string {
  return new Intl.DateTimeFormat(intlLocale(), {
    day: 'numeric',
    month: 'long',
    hour: '2-digit',
    minute: '2-digit',
  }).format(new Date(`${value.slice(0, 19)}Z`))
}

/** «3 декабря» из ключа даты. */
export function formatShortDay(key: string): string {
  return new Intl.DateTimeFormat(intlLocale(), { day: 'numeric', month: 'long' }).format(fromDateKey(key))
}

export function addDays(key: string, delta: number): string {
  const date = fromDateKey(key)

  date.setDate(date.getDate() + delta)

  return toDateKey(date)
}
