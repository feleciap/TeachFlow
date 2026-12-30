import { animate, stagger, svg } from 'animejs'

/** Анимации выключаются, если в системе включено «уменьшить движение». */
function reduced(): boolean {
  return window.matchMedia('(prefers-reduced-motion: reduce)').matches
}

/** Элементы мягко появляются друг за другом. */
export function staggerIn(targets: Element[]): void {
  if (targets.length === 0 || reduced()) return

  animate(targets, {
    opacity: [0, 1],
    translateY: [14, 0],
    delay: stagger(70),
    duration: 450,
    ease: 'outCubic',
  })
}

/** Линия «дорисовывается», как будто её ведёт карандаш. */
export function drawLine(path: SVGPathElement | null): void {
  if (!path || reduced()) return

  animate(svg.createDrawable(path), {
    draw: ['0 0', '0 1'],
    duration: 900,
    ease: 'inOutQuad',
  })
}

/** Экран плавно «выезжает» при переходе. */
export function fadeIn(target: Element | null): void {
  if (!target || reduced()) return

  animate(target, {
    opacity: [0, 1],
    translateY: [10, 0],
    duration: 280,
    ease: 'outQuad',
  })
}

/** Галочка «выскакивает» с лёгкой пружинкой: награда за сделанное. */
export function popIn(target: Element | null): void {
  if (!target || reduced()) return

  animate(target, {
    scale: [0.4, 1],
    opacity: [0, 1],
    duration: 600,
    ease: 'outElastic(1, .6)',
  })
}

/** Короткое «подмигивание» элемента, когда значение изменилось (оплата, остаток абонемента). */
export function pulse(target: Element | null): void {
  if (!target || reduced()) return

  animate(target, {
    scale: [1, 1.06, 1],
    duration: 450,
    ease: 'inOutQuad',
  })
}
