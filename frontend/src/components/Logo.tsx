import { useEffect, useRef } from 'react'
import { drawLine } from '../motion'

// Волна рисуется один раз за открытие приложения, а не на каждом экране.
let introPlayed = false

/** Знак TeachFlow: карандаш и волна. Цвета заданы здесь, чтобы знак выглядел одинаково везде. */
export function LogoMark({ size = 32 }: { size?: number }) {
  const wave = useRef<SVGPathElement>(null)

  useEffect(() => {
    if (introPlayed) return

    introPlayed = true
    drawLine(wave.current)
  }, [])

  return (
    <svg viewBox="0 0 64 64" width={size} height={size} aria-hidden="true" focusable="false">
      <rect width="64" height="64" rx="16" fill="#FFB703" />
      <g transform="translate(6 -4) rotate(45 32 32)">
        <rect x="27" y="8" width="10" height="34" rx="2" fill="#1F2A5C" />
        <rect x="27" y="14" width="10" height="4" fill="#FFB703" />
        <path d="M27 42H37L32 52Z" fill="#1F2A5C" />
      </g>
      <path
        ref={wave}
        d="M12 54C18 49 24 49 29 53C34 57 41 57 52 48"
        fill="none"
        stroke="#1F2A5C"
        strokeWidth="3.5"
        strokeLinecap="round"
      />
    </svg>
  )
}

/** Знак и название: «Teach» жирнее, «Flow» тоньше. */
export function Brand({ size = 32 }: { size?: number }) {
  return (
    <span className="brand-lockup">
      <LogoMark size={size} />
      <span className="brand-word">
        <strong>Teach</strong>Flow
      </span>
    </span>
  )
}
