import { flushPromises, mount } from '@vue/test-utils'
import { beforeEach, expect, test, vi } from 'vitest'
import { apiKey } from '../api/api'
import type { LightRange } from '../api/api'
import { demoApi } from '../api/demo'
import { clearData, put } from '../lib/data'
import { dialShape, rpmScale } from './dial'
import { addColor, colorAt, colorName, DEFAULT_GAUGE, dropColor, moveColor, removeColor } from './gauge-colors'
import GaugeColorsPanel from './GaugeColorsPanel.vue'
import SpeedDial from './SpeedDial.vue'

const COLORS: LightRange[] = [[50, '#00ff00'], [70, '#ff0000']]

beforeEach(clearData)

test('colours blend between their temperatures', () => {
  expect([0, 50, 60, 70, 100].map((temp) => colorAt(COLORS, temp))).toEqual(['#00ff00', '#00ff00', '#808000', '#ff0000', '#ff0000'])
  expect(DEFAULT_GAUGE.map(([, color]) => colorName(color))).toEqual(['Green', 'Yellow', 'Orange', 'Red'])
  expect(['#0050ff', '#ffffff', '#000000', '#ff00aa'].map(colorName)).toEqual(['Blue', 'White', 'Black', 'Pink'])
})

test('colours move, and can be added and removed', () => {
  expect([moveColor(COLORS, 0, 90)[0]![0], moveColor(COLORS, 0, -4)[0]![0], moveColor(COLORS, 1, 300)[1]![0]]).toEqual([69, 0, 100])
  expect(addColor(COLORS)[1]).toEqual([60, '#808000'])
  let colors: LightRange[] = [[99, '#00ff00'], [100, '#ff0000']]
  for (let n = 0; n < 9; n++) colors = addColor(colors)
  expect([colors.length, colors.every(([temp], at) => temp <= 100 && (!at || temp > colors[at - 1]![0]))]).toEqual([8, true])
  expect(dropColor(DEFAULT_GAUGE)).toHaveLength(3)
  expect([dropColor(COLORS), removeColor(COLORS, 0)]).toEqual([COLORS, COLORS])
})

test('the halves meet at the bottom and the top, CPU left', () => {
  const { at } = dialShape(false)
  expect([at(1, 0, 100).y > at(1, 1, 100).y, at(1, .5, 100).x < at(-1, .5, 100).x]).toEqual([true, true])
  const lying = dialShape(true)
  expect([lying.at(1, .5, 100).y < lying.at(-1, .5, 100).y, lying.at(-1, 0, 100).x < lying.at(-1, 1, 100).x]).toEqual([true, true])
})

test('the RPM scale leaves out speeds that fans hardly have', () => {
  const { marks, share } = rpmScale(3000, 6300)
  expect(marks).toEqual([3000, 3500, 4000, 4500, 5000, 5500, 6000])
  expect([0, 3000, 4650, 6300, 7000].map(share)).toEqual([0, 0, .5, 1, 1])
  expect([rpmScale(0, 1000).marks[0], rpmScale(10000, 20000).marks.length]).toEqual([0, 6])
  expect(rpmScale(2600, 6700).marks).toEqual([3000, 4000, 5000, 6000])
})

test('the dial speaks its values, also without a GPU', () => {
  const page = mount(SpeedDial, { props: { colors: COLORS, minRpm: 3000, maxRpm: 6000, chips: [{ name: 'CPU', temp: 63, none: '–', rpm: 2500, speed: 'about 40 %' }, { name: 'GPU', temp: null, none: 'Off', rpm: 0, extra: null }] } })
  expect(page.findAll('li').map((one) => one.text())).toEqual(['CPU: 63 °C, fan 2,500 RPM, about 40 %', 'GPU: Off, fan 0 RPM'])
  expect(page.findAll('.hand')).toHaveLength(3)
})

test('a moved gauge colour is saved with the other settings', async () => {
  vi.useFakeTimers()
  const setLighting = vi.fn(async () => {}), api = { ...demoApi(0), setLighting }
  const loading = api.getState()
  await vi.runAllTimersAsync()
  put(api, 'state', await loading)
  const page = mount(GaugeColorsPanel, { global: { provide: { [apiKey as symbol]: api } } })
  await page.get('[role=slider]').trigger('keydown', { key: 'ArrowLeft' })
  vi.advanceTimersByTime(600)
  await flushPromises()
  expect(setLighting).toHaveBeenCalledWith(expect.objectContaining({ enabled: true, gauge: [[49, '#00d060'], ...DEFAULT_GAUGE.slice(1)] }))
  page.unmount()
  vi.useRealTimers()
})
