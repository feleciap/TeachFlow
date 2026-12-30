import { useEffect, useRef, useState } from 'react'
import { BigButtons, type BigButton } from '../components/BigButtons'
import { useI18n } from '../i18n/useI18n'
import { popIn, pulse } from '../motion'
import {
  QUESTIONS_PER_ROUND,
  makeDeck,
  makeQuestion,
  starsFor,
  type MathLevel,
  type MathMode,
  type MathQuestion,
} from '../games/mathRules'

type Game = 'math' | 'memory'

/** Лёгкие игры для ребёнка. Ничего не сохраняется и не уходит на сервер. */
export function GamesScreen() {
  const { t } = useI18n()
  const [game, setGame] = useState<Game | null>(null)

  if (game === null) {
    const items: BigButton[] = [
      { id: 'math', tone: 'homework', icon: '➕', title: t('games.math'), hint: t('games.mathHint') },
      { id: 'memory', tone: 'online', icon: '🃏', title: t('games.memory'), hint: t('games.memoryHint') },
    ]

    return (
      <main className="screen">
        <h2>{t('hub.games')}</h2>
        <BigButtons items={items} onPick={(id) => setGame(id as Game)} />
      </main>
    )
  }

  return (
    <main className="screen stack">
      <button className="button-quiet" type="button" onClick={() => setGame(null)}>
        {t('games.all')}
      </button>
      {game === 'math' ? <MathGame /> : <MemoryGame />}
    </main>
  )
}

function Stars({ count }: { count: number }) {
  const ref = useRef<HTMLDivElement>(null)

  useEffect(() => {
    popIn(ref.current)
  }, [])

  return (
    <div ref={ref} className="game-stars" aria-label={`${count} / 3`}>
      {[1, 2, 3].map((n) => (
        <span key={n}>{n <= count ? '⭐' : '☆'}</span>
      ))}
    </div>
  )
}

function MathGame() {
  const { t } = useI18n()
  const [mode, setMode] = useState<MathMode>('add')
  const [level, setLevel] = useState<MathLevel>(10)
  const [started, setStarted] = useState(false)
  const [question, setQuestion] = useState<MathQuestion | null>(null)
  const [number, setNumber] = useState(1)
  const [correct, setCorrect] = useState(0)
  const [picked, setPicked] = useState<number | null>(null)
  const [done, setDone] = useState(false)
  const card = useRef<HTMLDivElement>(null)

  function start() {
    setStarted(true)
    setDone(false)
    setNumber(1)
    setCorrect(0)
    setPicked(null)
    setQuestion(makeQuestion(mode, level))
  }

  function answer(value: number) {
    if (picked !== null || !question) return
    setPicked(value)
    if (value === question.answer) setCorrect((c) => c + 1)
    pulse(card.current)

    window.setTimeout(() => {
      if (number >= QUESTIONS_PER_ROUND) {
        setDone(true)
        return
      }
      setNumber((n) => n + 1)
      setPicked(null)
      setQuestion(makeQuestion(mode, level))
    }, 700)
  }

  if (!started) {
    const modes: [MathMode, string][] = [
      ['add', '+'],
      ['sub', '−'],
      ['mul', '×'],
      ['mix', '+ − ×'],
    ]

    return (
      <section className="card stack">
        <h2>{t('games.math')}</h2>
        <span className="field-label">{t('games.action')}</span>
        <div className="row">
          {modes.map(([id, label]) => (
            <button
              key={id}
              type="button"
              className={mode === id ? 'button button-small' : 'button-quiet'}
              onClick={() => setMode(id)}
            >
              {label}
            </button>
          ))}
        </div>
        <span className="field-label">{t('games.upTo')}</span>
        <div className="row">
          {([10, 20, 100] as MathLevel[]).map((n) => (
            <button
              key={n}
              type="button"
              className={level === n ? 'button button-small' : 'button-quiet'}
              onClick={() => setLevel(n)}
            >
              {n}
            </button>
          ))}
        </div>
        <button className="button" type="button" onClick={start}>
          {t('games.start')}
        </button>
      </section>
    )
  }

  if (done) {
    return (
      <section className="card stack game-center">
        <Stars count={starsFor(correct)} />
        <h2>{t('games.result', { correct, total: QUESTIONS_PER_ROUND })}</h2>
        <button className="button" type="button" onClick={start}>
          {t('games.again')}
        </button>
        <button className="button-quiet" type="button" onClick={() => setStarted(false)}>
          {t('games.settings')}
        </button>
      </section>
    )
  }

  return (
    <section className="card stack game-center" ref={card}>
      <span className="hint">
        {number} / {QUESTIONS_PER_ROUND}
      </span>
      <div className="game-question">{question?.text} = ?</div>
      <div className="game-options">
        {question?.options.map((option) => {
          const state =
            picked === null ? '' : option === question.answer ? ' game-right' : option === picked ? ' game-wrong' : ''
          return (
            <button key={option} type="button" className={`game-option${state}`} onClick={() => answer(option)}>
              {option}
            </button>
          )
        })}
      </div>
    </section>
  )
}

const SYMBOLS = ['🐱', '🐶', '🦊', '🐸', '🐼', '🦉']

function MemoryGame() {
  const { t } = useI18n()
  const [deck, setDeck] = useState(() => makeDeck(SYMBOLS))
  const [open, setOpen] = useState<number[]>([])
  const [matched, setMatched] = useState<string[]>([])
  const [moves, setMoves] = useState(0)

  const won = matched.length === SYMBOLS.length

  function flip(id: number) {
    if (open.length === 2 || open.includes(id)) return
    const card = deck.find((c) => c.id === id)
    if (!card || matched.includes(card.symbol)) return

    const next = [...open, id]
    setOpen(next)
    if (next.length < 2) return

    setMoves((m) => m + 1)
    const [a, b] = next.map((n) => deck.find((c) => c.id === n)!)
    if (a!.symbol === b!.symbol) {
      setMatched((m) => [...m, a!.symbol])
      setOpen([])
    } else {
      window.setTimeout(() => setOpen([]), 800)
    }
  }

  function restart() {
    setDeck(makeDeck(SYMBOLS))
    setOpen([])
    setMatched([])
    setMoves(0)
  }

  return (
    <section className="card stack game-center">
      <h2>{t('games.memory')}</h2>
      <span className="hint">{t('games.moves', { n: moves })}</span>
      <div className="game-grid">
        {deck.map((card) => {
          const shown = open.includes(card.id) || matched.includes(card.symbol)
          return (
            <button
              key={card.id}
              type="button"
              className={`game-card${shown ? ' game-card-open' : ''}`}
              aria-label={shown ? card.symbol : '?'}
              onClick={() => flip(card.id)}
            >
              {shown ? card.symbol : ''}
            </button>
          )
        })}
      </div>
      {won && (
        <>
          <Stars count={moves <= 8 ? 3 : moves <= 12 ? 2 : 1} />
          <button className="button" type="button" onClick={restart}>
            {t('games.again')}
          </button>
        </>
      )}
    </section>
  )
}
