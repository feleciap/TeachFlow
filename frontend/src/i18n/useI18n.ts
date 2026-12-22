import { useCallback, useSyncExternalStore } from 'react'
import { getLang, setLang, subscribe, translate, type Lang } from './core'
import type { Key } from './dictionaries'

/** Язык и функция перевода. Экран с этим хуком сам перерисуется при смене языка. */
export function useI18n() {
  const lang = useSyncExternalStore(subscribe, getLang)

  // Зависимость от lang нужна, чтобы t менялся вместе с языком.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const t = useCallback((key: Key, params?: Record<string, string | number>) => translate(key, params), [lang])

  return { lang, setLang: (next: Lang) => setLang(next), t }
}
