import { useCallback, useState } from 'react'

/**
 * Как useState, но значение переживает обновление страницы (хранится в sessionStorage вкладки).
 * parse: проверяет сохранённое значение; если оно не подходит, берём initial.
 */
export function usePersistentState<T>(
  key: string,
  initial: T,
  parse: (raw: unknown) => T | undefined = (raw) => raw as T,
): [T, (next: T) => void] {
  const [value, setValue] = useState<T>(() => {
    try {
      const raw = window.sessionStorage.getItem(`tf_${key}`)

      if (raw !== null) {
        const parsed = parse(JSON.parse(raw))

        if (parsed !== undefined) return parsed
      }
    } catch {
      // Хранилище может быть недоступно: работаем без него.
    }

    return initial
  })

  const set = useCallback(
    (next: T) => {
      setValue(next)

      try {
        window.sessionStorage.setItem(`tf_${key}`, JSON.stringify(next))
      } catch {
        // Не критично.
      }
    },
    [key],
  )

  return [value, set]
}
