import { useCallback, useState } from 'react'
import { errorMessage } from '../api/client'

/** Состояние отправки формы: идёт ли запрос и что показать при ошибке. */
export function useSubmit() {
  const [pending, setPending] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const run = useCallback(async (action: () => Promise<void>) => {
    setPending(true)
    setError(null)

    try {
      await action()
    } catch (caught) {
      setError(errorMessage(caught))
    } finally {
      setPending(false)
    }
  }, [])

  return { pending, error, run }
}
