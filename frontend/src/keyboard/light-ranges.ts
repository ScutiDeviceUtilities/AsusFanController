import type { LightRange, Lighting } from '../api/api'

export const HIGHEST = 100
/** The engine takes no fewer and no more. */
export const LEAST = 2, MOST = 8

/** The start stops one degree before its neighbours. The first range always starts at 0. */
export function moveStart(ranges: LightRange[], index: number, start: number): LightRange[] {
  if (!index || !Number.isFinite(start)) return ranges
  const low = ranges[index - 1][0] + 1, high = index < ranges.length - 1 ? ranges[index + 1][0] - 1 : HIGHEST
  return ranges.map(([old, color], at) => [at === index ? Math.min(high, Math.max(low, Math.round(start))) : old, color])
}

export const paint = (ranges: LightRange[], index: number, color: string): LightRange[] => ranges.map(([start, old], at) => [start, at === index ? color : old])

export const sameRanges = (a: LightRange[], b: LightRange[]) => JSON.stringify(a) === JSON.stringify(b)

/** The range below takes the place. Without the first one, the next starts at 0. */
export const removeRange = (ranges: LightRange[], index: number): LightRange[] =>
  ranges.length <= LEAST ? ranges : ranges.filter((_, at) => at !== index).map(([start, color], at) => [at ? start : 0, color])

const widthOf = (ranges: LightRange[], index: number) => (ranges[index + 1]?.[0] ?? HIGHEST) - ranges[index][0]

/** Removes the smallest range, but keeps the coolest and the hottest colour. */
export function dropRange(ranges: LightRange[]): LightRange[] {
  const inner = ranges.map((_, index) => index).slice(1, -1)
  return inner.length ? removeRange(ranges, inner.reduce((best, index) => widthOf(ranges, index) < widthOf(ranges, best) ? index : best)) : ranges
}

export const halfway = (one: string, other: string) => '#' + [1, 3, 5]
  .map((at) => Math.round((parseInt(one.slice(at, at + 2), 16) + parseInt(other.slice(at, at + 2), 16)) / 2).toString(16).padStart(2, '0')).join('')

/** A chip is seldom colder, so new colours go above it. */
const USUAL_LOW = 30

/** Splits the largest range, with a colour between its neighbours. */
export function addRange(ranges: LightRange[]): LightRange[] {
  if (ranges.length >= MOST) return ranges
  const low = ranges[1][0] > USUAL_LOW + 1 ? USUAL_LOW : 0
  const room = (index: number) => index ? widthOf(ranges, index) : ranges[1][0] - low
  const index = ranges.reduce((best, _, at) => room(at) > room(best) ? at : best, 0)
  const [start, color] = ranges[index], middle = (index ? start : low) + Math.floor(room(index) / 2), next = ranges[index + 1]
  // The hottest colour stays the hottest.
  const halves: LightRange[] = next ? [[start, color], [middle, halfway(color, next[1])]] : [[start, halfway(ranges[index - 1][1], color)], [middle, color]]
  return [...ranges.slice(0, index), ...halves, ...ranges.slice(index + 1)]
}

/** Pure screen colours glare on the page. The keyboard gets the exact colour. */
export const shownColor = (color: string) => `color-mix(in oklab, ${color} 82%, #a0a0a0)`

export const rangeName = (ranges: LightRange[], index: number) =>
  !index ? `Below ${ranges[1][0]} °C` : index === ranges.length - 1 ? `${ranges[index][0]} °C and hotter` : `${ranges[index][0]} to ${ranges[index + 1][0] - 1} °C`

/** The chips that colour the keyboard now, from left to right. */
export function leaders(source: Lighting['source'], cpu: number | null, gpu: number | null): { chip: string; temp: number | null }[] {
  const chips = [{ chip: 'CPU', temp: cpu }, { chip: 'GPU', temp: gpu }]
  if (source === 'auto' && gpu !== null) return chips
  return [chips[source === 'gpu' ? 1 : 0]]
}
