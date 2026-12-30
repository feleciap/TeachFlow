/** Чистая логика игры «Примеры на скорость»: без React, легко проверить. */

export type MathMode = 'add' | 'sub' | 'mul' | 'mix'
export type MathLevel = 10 | 20 | 100

export interface MathQuestion {
  text: string
  answer: number
  options: number[]
}

export const QUESTIONS_PER_ROUND = 10

function rand(min: number, max: number): number {
  return Math.floor(Math.random() * (max - min + 1)) + min
}

function shuffle<T>(items: T[]): T[] {
  const copy = [...items]
  for (let i = copy.length - 1; i > 0; i--) {
    const j = rand(0, i)
    ;[copy[i], copy[j]] = [copy[j]!, copy[i]!]
  }
  return copy
}

function pickOperation(mode: MathMode): Exclude<MathMode, 'mix'> {
  if (mode !== 'mix') return mode
  return (['add', 'sub', 'mul'] as const)[rand(0, 2)]!
}

/** Неправильные ответы: рядом с верным, без повторов и без отрицательных. */
export function makeOptions(answer: number): number[] {
  const options = new Set<number>([answer])
  let guard = 0

  while (options.size < 4 && guard < 100) {
    guard += 1
    const candidate = answer + rand(-5, 5)
    if (candidate >= 0) options.add(candidate)
  }
  // Крайний случай: добиваем подряд идущими числами.
  for (let n = answer + 1; options.size < 4; n++) options.add(n)

  return shuffle([...options])
}

export function makeQuestion(mode: MathMode, level: MathLevel): MathQuestion {
  const op = pickOperation(mode)
  let a: number
  let b: number
  let answer: number
  let symbol: string

  if (op === 'mul') {
    // Таблица умножения: множители до 10 (на уровне 10 — до 5).
    const top = level === 10 ? 5 : 10
    a = rand(2, top)
    b = rand(2, top)
    answer = a * b
    symbol = '×'
  } else if (op === 'add') {
    a = rand(1, level - 1)
    b = rand(1, level - a)
    answer = a + b
    symbol = '+'
  } else {
    a = rand(2, level)
    b = rand(1, a)
    answer = a - b
    symbol = '−'
  }

  return { text: `${a} ${symbol} ${b}`, answer, options: makeOptions(answer) }
}

/** 1–3 звезды за раунд; 0, если почти всё мимо. */
export function starsFor(correct: number, total: number = QUESTIONS_PER_ROUND): number {
  const share = correct / total
  if (share >= 0.9) return 3
  if (share >= 0.7) return 2
  if (share >= 0.4) return 1
  return 0
}

/** Колода для «Найди пару»: каждая картинка дважды, перемешана. */
export function makeDeck(symbols: string[]): { id: number; symbol: string }[] {
  return shuffle([...symbols, ...symbols]).map((symbol, id) => ({ id, symbol }))
}
