import { expect, test } from 'vitest'
import { curveOf, scaleOf, spotsOf } from './history-view'

test('readings close together become one spot, and an off GPU stays a gap', () => {
  const read = (at: number, temp: number, gpu: number | null) => ({ at, temp, gpu, rpms: [temp * 100] })
  expect(spotsOf([read(1, 10, 10), read(10, 50, null), read(11, 60, 40), read(12, 70, null), read(99, 10, 10)], 9, 20, 2)).toEqual([
    { at: 10.5, values: [55, 40, 5500] },
    { at: 12, values: [70, null, 7000] },
  ])
})

test('a scale fits its values and starts at zero at the earliest', () => {
  for (const [low, high] of [[48, 77], [60, 60], [0, 0], [3870, 6666], [2, 99]]) {
    const { from, step } = scaleOf([low, high], high > 200 ? [250, 500, 1000, 2000] : [5, 10, 20, 25, 50], 4)
    expect(from).toBeGreaterThanOrEqual(0)
    expect(from).toBeLessThanOrEqual(low)
    expect(from + 4 * step).toBeGreaterThanOrEqual(high)
  }
  expect(scaleOf([], [5, 50], 4)).toEqual({ from: 0, step: 50 })
})

test('a curve passes every point and does not swing past a peak', () => {
  expect([curveOf([]), curveOf([[1, 2]])]).toEqual(['', 'M1.0 2.0h0'])
  expect(curveOf([[0, 0], [3, 9], [6, 0]])).toBe('M0.0 0.0C1.0 3.0 2.0 9.0 3.0 9.0C4.0 9.0 5.0 3.0 6.0 0.0')
})
