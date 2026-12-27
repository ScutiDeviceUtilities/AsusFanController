import type { CurvePoint } from '../api/api'

/** What the engine takes: 2 to 20 points, rising in temperature, both numbers from 0 to 100. */
export const LEAST = 2
export const MOST = 20
const DEFAULT: CurvePoint[] = [[40, 20], [60, 50], [80, 100]]

const within = (value: number, low: number, high: number) => Math.min(high, Math.max(low, value))
const whole = (value: number) => within(Math.round(value), 0, 100)

/** A curve of an older version can hold two points at one temperature, or points above 100 °C. */
export function cleaned(points: CurvePoint[]): CurvePoint[] {
  const sorted = points.map(([temp, speed]): CurvePoint => [within(temp, 0, 100), whole(speed)]).sort((a, b) => a[0] - b[0])
  // The faster of two points stays: too much cooling harms nothing.
  const rising = sorted.reduce<CurvePoint[]>((kept, point) => {
    const last = kept.at(-1)
    if (last?.[0] !== point[0]) kept.push(point)
    else if (point[1] > last[1]) kept[kept.length - 1] = point
    return kept
  }, [])
  return rising.length < LEAST ? DEFAULT : rising
}

/** The point stops one degree before its neighbours. */
export function movePoint(points: CurvePoint[], index: number, temp: number, speed: number): CurvePoint[] {
  const low = index ? Math.floor(points[index - 1][0]) + 1 : 0
  const high = index < points.length - 1 ? Math.ceil(points[index + 1][0]) - 1 : 100
  const next: CurvePoint = [low > high ? points[index][0] : within(Math.round(temp), low, high), whole(speed)]
  return points.map((point, at) => at === index ? next : point)
}

/** Undefined when the curve is full or has a point at this temperature. */
export function addPoint(points: CurvePoint[], temp: number, speed: number): { points: CurvePoint[]; index: number } | undefined {
  const point: CurvePoint = [whole(temp), whole(speed)]
  if (points.length >= MOST || points.some(([at]) => at === point[0])) return undefined
  const next = [...points, point].sort((a, b) => a[0] - b[0])
  return { points: next, index: next.indexOf(point) }
}

export const removePoint = (points: CurvePoint[], index: number) => points.length <= LEAST ? points : points.filter((_, at) => at !== index)

/** The speed the curve gives, as `FanCurve.interpolate` in curve.py. */
export function speedAt(points: CurvePoint[], temp: number): number {
  const after = points.findIndex(([at]) => at >= temp)
  if (after < 0) return points.at(-1)![1]
  if (!after) return points[0][1]
  const [t1, s1] = points[after - 1], [t2, s2] = points[after]
  return Math.round(s1 + (temp - t1) / (t2 - t1) * (s2 - s1))
}

/** A new point on the line, in the middle of the widest gap. The edges count as gaps too. */
export function addBetween(points: CurvePoint[]) {
  const stops = [0, ...points.map(([temp]) => temp), 100]
  const gaps = stops.slice(1).map((stop, index) => ({ size: stop - stops[index], middle: (stop + stops[index]) / 2 }))
  const { middle } = gaps.reduce((best, gap) => gap.size > best.size ? gap : best)
  return addPoint(points, middle, speedAt(points, middle))
}

export const sameCurve = (a: CurvePoint[], b: CurvePoint[]) => JSON.stringify(a) === JSON.stringify(b)
