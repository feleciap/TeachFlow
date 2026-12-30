import { useLayoutEffect, useRef, type ReactNode } from 'react'
import { fadeIn } from '../motion'

/** Обёртка: содержимое мягко появляется при каждом открытии раздела. */
export function ScreenFade({ children }: { children: ReactNode }) {
  const ref = useRef<HTMLDivElement>(null)

  useLayoutEffect(() => {
    fadeIn(ref.current)
  }, [])

  return <div ref={ref}>{children}</div>
}
