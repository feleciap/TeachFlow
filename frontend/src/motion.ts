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
