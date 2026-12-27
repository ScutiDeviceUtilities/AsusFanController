import type { Reading } from '../api/api'

/** Seconds the graph can show, from closest to widest. */
export const SPANS = [30, 60, 120, 300, 600, 1800, 3600]
export const spanText = (span: number) => span < 60 ? `${span} s` : span < 3600 ? `${span / 60} min` : `${span / 3600} h`
export const spanWords = (span: number) => span < 60 ? `${span} seconds` : span === 60 ? 'minute' : span === 3600 ? 'hour' : `${span / 60} minutes`

/** The average of the readings in one step of time: CPU, GPU, then each fan. */
export interface Spot { at: number; values: (number | null)[] }

/** The steps stand still while time moves, so a line does not change behind the newest reading. */
export function spotsOf(readings: Reading[], from: number, to: number, width: number): Spot[] {
  const groups = new Map<number, Reading[]>()
  for (const reading of readings) {
    if (reading.at < from - 2 * width || reading.at > to + 2 * width) continue
    const step = Math.floor(reading.at / width), group = groups.get(step)
    if (group) group.push(reading)
    else groups.set(step, [reading])
  }
  const mean = (values: (number | null | undefined)[]) => {
    const known = values.filter((value) => value != null)
    return known.length ? known.reduce((total, value) => total + value, 0) / known.length : null
  }
  return [...groups.values()].map((group) => ({
    at: mean(group.map(({ at }) => at))!,
    values: [mean(group.map(({ temp }) => temp)), mean(group.map(({ gpu }) => gpu)), ...group.at(-1)!.rpms.map((_, fan) => mean(group.map(({ rpms }) => rpms[fan])))],
  }))
}

/** Where a scale starts and its step, so that `parts` steps hold every value. */
export function scaleOf(values: number[], steps: number[], parts: number): { from: number; step: number } {
  const widest = { from: 0, step: steps.at(-1)! }
  if (!values.length) return widest
  const low = Math.min(...values), high = Math.max(...values)
  for (const step of steps) {
    const from = Math.max(0, Math.floor((low - step * .15) / step) * step)
    if (from + parts * step >= high + step * .1) return { from, step }
  }
  return widest
}

/** An SVG path through every point that never swings past one. */
export function curveOf(points: [x: number, y: number][]): string {
  const text = (...numbers: number[]) => numbers.map((number) => number.toFixed(1)).join(' ')
  const last = points.length - 1
  if (last < 1) return last ? '' : `M${text(...points[0])}h0`
  const slopes = points.slice(1).map(([x, y], index) => (y - points[index][1]) / (x - points[index][0]))
  const leans = points.map((_, index) => {
    if (!index || index === last) return slopes[index ? last - 1 : 0]
    const before = slopes[index - 1], after = slopes[index]
    return before * after <= 0 ? 0 : 2 * before * after / (before + after)
  })
  return `M${text(...points[0])}` + points.slice(1).map(([x, y], index) => {
    const [fromX, fromY] = points[index], third = (x - fromX) / 3
    return `C${text(fromX + third, fromY + third * leans[index], x - third, y - third * leans[index + 1], x, y)}`
  }).join('')
}
