import type { LightRange } from '../api/api'
import { halfway, HIGHEST, LEAST, MOST, shownColor } from '../keyboard/light-ranges'

/** The same as in `lighting.py`, for a page that has no engine yet. */
export const DEFAULT_GAUGE: LightRange[] = [[50, '#00d060'], [65, '#ffc800'], [75, '#ff6a00'], [85, '#ff0000']]

const parts = (color: string) => [1, 3, 5].map((at) => parseInt(color.slice(at, at + 2), 16))

/** The colour at a temperature, the one the keyboard gets too. */
export function colorAt(colors: LightRange[], temp: number): string {
  const next = colors.findIndex(([at]) => at > temp)
  if (next === 0) return colors[0][1]
  if (next < 0) return colors.at(-1)![1]
  const [low, cool] = colors[next - 1], [high, warm] = colors[next], from = parts(cool), to = parts(warm)
  return '#' + from.map((one, at) => Math.round(one + (to[at] - one) * (temp - low) / (high - low)).toString(16).padStart(2, '0')).join('')
}

export const gradientOf = (colors: LightRange[]) => `linear-gradient(90deg, ${colors.map(([at, color]) => `${shownColor(color)} ${at}%`).join(', ')})`
/** The own ranges of the keyboard change at once, without a blend. */
export const stepsOf = (ranges: LightRange[]) =>
  `linear-gradient(90deg, ${ranges.map(([start, color], index) => `${shownColor(color)} ${start}% ${ranges[index + 1]?.[0] ?? HIGHEST}%`).join(', ')})`

export function moveColor(colors: LightRange[], index: number, temp: number): LightRange[] {
  if (!Number.isFinite(temp)) return colors
  const low = index ? colors[index - 1][0] + 1 : 0, high = index < colors.length - 1 ? colors[index + 1][0] - 1 : HIGHEST
  return colors.map(([old, color], at) => [at === index ? Math.min(high, Math.max(low, Math.round(temp))) : old, color])
}

export const removeColor = (colors: LightRange[], index: number) => colors.length <= LEAST ? colors : colors.filter((_, at) => at !== index)

const gaps = (colors: LightRange[]) => colors.slice(1).map(([temp], index) => temp - colors[index][0])

/** Adds a colour in the middle of the widest gap. */
export function addColor(colors: LightRange[]): LightRange[] {
  const all = gaps(colors), widest = Math.max(...all), index = all.indexOf(widest)
  // Without a gap there is room below or above all colours.
  if (colors.length >= MOST) return colors
  if (widest < 2) return colors[0][0] ? [[colors[0][0] - 1, colors[0][1]], ...colors] : [...colors, [colors.at(-1)![0] + 1, colors.at(-1)![1]]]
  const [low, cool] = colors[index], warm = colors[index + 1][1]
  return [...colors.slice(0, index + 1), [low + Math.floor(widest / 2), halfway(cool, warm)], ...colors.slice(index + 1)]
}

/** Removes the colour closest to its neighbours, but never the coolest or the hottest. */
export function dropColor(colors: LightRange[]): LightRange[] {
  const room = (index: number) => colors[index + 1][0] - colors[index - 1][0]
  const inner = colors.map((_, index) => index).slice(1, -1)
  return inner.length ? removeColor(colors, inner.reduce((best, index) => room(index) < room(best) ? index : best)) : colors
}

const HUES: [number, string][] = [[15, 'Red'], [42, 'Orange'], [70, 'Yellow'], [165, 'Green'], [200, 'Cyan'], [255, 'Blue'], [290, 'Purple'], [340, 'Pink'], [361, 'Red']]
export function colorName(color: string): string {
  const [red, green, blue] = parts(color), high = Math.max(red, green, blue), span = high - Math.min(red, green, blue)
  if (high < 32) return 'Black'
  if (span < high * .12) return high > 200 ? 'White' : 'Grey'
  const turn = high === red ? (green - blue) / span : high === green ? 2 + (blue - red) / span : 4 + (red - green) / span
  return HUES.find(([end]) => (turn * 60 + 360) % 360 < end)![1]
}
