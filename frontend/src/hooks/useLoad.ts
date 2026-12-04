import { useCallback, useEffect, useRef, useState } from 'react'
import { errorMessage } from '../api/client'

interface State<T> {
  key: string
  data?: T
  error?: string
}

/**
 * Загружает данные при смене key и по вызову reload().
 * Пока идёт перезагрузка, остаются прежние данные: экран не мигает.
 */
export function useLoad<T>(loader: () => Promise<T>, key: string) {
  const [tick, setTick] = useState(0)
  const [state, setState] = useState<State<T> | null>(null)
  const loaderRef = useRef(loader)

  useEffect(() => {
    loaderRef.current = loader
  })

  const fullKey = `${key}|${tick}`

  useEffect(() => {
    let cancelled = false

    loaderRef
      .current()
      .then((data) => {
        if (!cancelled) setState({ key: fullKey, data })
      })
      .catch((error: unknown) => {
        if (!cancelled) setState({ key: fullKey, error: errorMessage(error) })
      })

    return () => {
      cancelled = true
    }
  }, [fullKey])

  const reload = useCallback(() => setTick((value) => value + 1), [])

  return {
    data: state?.data,
    error: state?.key === fullKey ? (state?.error ?? null) : null,
    loading: state === null || (state.key !== fullKey && state.data === undefined),
    reload,
  }
}
