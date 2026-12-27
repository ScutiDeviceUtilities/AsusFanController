import { HIGHEST } from './light-ranges'

/** The half circle of the gauge: 0 °C at the left end, 100 °C at the right end. */
export const CENTER = 150, RADIUS = 120

export function pointAt(temp: number, radius = RADIUS): { x: number; y: number } {
  const angle = Math.PI * (1 - temp / HIGHEST)
  return { x: CENTER + radius * Math.cos(angle), y: CENTER - radius * Math.sin(angle) }
}
export function arcOf(from: number, to: number): string {
  const start = pointAt(from), end = pointAt(to)
  return `M${start.x} ${start.y}A${RADIUS} ${RADIUS} 0 0 1 ${end.x} ${end.y}`
}
/** The temperature in the direction of a point. Below the gauge it is the nearest end. */
export function tempAt(x: number, y: number): number {
  if (y >= CENTER) return x < CENTER ? 0 : HIGHEST
  return HIGHEST * (1 - Math.atan2(CENTER - y, x - CENTER) / Math.PI)
}
