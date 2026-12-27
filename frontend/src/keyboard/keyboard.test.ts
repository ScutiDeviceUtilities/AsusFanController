import { flushPromises, mount } from '@vue/test-utils'
import { beforeEach, expect, test, vi } from 'vitest'
import { apiKey } from '../api/api'
import type { LightRange } from '../api/api'
import { demoApi } from '../api/demo'
import { ApiError } from '../api/host'
import { clearData, put } from '../lib/data'
import { pointAt, tempAt } from './gauge'
import LightRangePanel from './LightRangePanel.vue'
import SelectMenu from '../ui/SelectMenu.vue'
import KeyboardView from '../views/KeyboardView.vue'
import { addRange, dropRange, leaders, moveStart, rangeName, removeRange } from './light-ranges'

const RANGES: LightRange[] = [[0, '#0000ff'], [50, '#00ff00'], [70, '#ff0000']]

beforeEach(clearData)

test('a range always starts between its neighbours', () => {
  expect(moveStart(RANGES, 1, 90)[1]).toEqual([69, '#00ff00'])
  expect(moveStart(RANGES, 1, -4)[1]).toEqual([1, '#00ff00'])
  expect(moveStart(RANGES, 2, 300)[2]).toEqual([100, '#ff0000'])
  expect([moveStart(RANGES, 0, 9), moveStart(RANGES, 1, NaN)]).toEqual([RANGES, RANGES])
  expect(RANGES.map((_, index) => rangeName(RANGES, index))).toEqual(['Below 50 °C', '50 to 69 °C', '70 °C and hotter'])
})

test('colours can be added and removed', () => {
  expect(addRange(RANGES)).toEqual([[0, '#0000ff'], [50, '#00ff00'], [70, '#808000'], [85, '#ff0000']])
  expect(addRange([[0, '#0000ff'], [85, '#ff0000']])[1]).toEqual([57, '#800080'])
  expect(addRange([[0, '#000000'], [99, '#111111'], [100, '#222222']])).toHaveLength(4)
  let ranges = RANGES
  for (let n = 0; n < 9; n++) ranges = addRange(ranges)
  expect([ranges.length, ranges.every(([start], at) => !at || start > ranges[at - 1]![0])]).toEqual([8, true])
  expect(dropRange(RANGES)).toEqual([[0, '#0000ff'], [70, '#ff0000']])
  expect(removeRange(RANGES, 0)).toEqual([[0, '#00ff00'], [70, '#ff0000']])
  expect(removeRange(dropRange(RANGES), 0)).toHaveLength(2)
})

test('the gauge finds the temperature under the pointer', () => {
  for (const temp of [10, 50, 85]) expect(tempAt(pointAt(temp).x, pointAt(temp).y)).toBeCloseTo(temp)
  expect([tempAt(20, 200), tempAt(280, 200)]).toEqual([0, 100])
})

test('a handle moves with the arrow keys and saves once', async () => {
  vi.useFakeTimers()
  const page = mount(LightRangePanel, { props: { ranges: RANGES, temp: 40, chip: 'CPU' } }), handle = page.get('[role=slider]')
  await handle.trigger('keydown', { key: 'ArrowRight' })
  await handle.trigger('keydown', { key: 'ArrowRight', shiftKey: true })
  expect([handle.attributes('aria-valuenow'), page.emitted('save')]).toEqual(['56', undefined])
  vi.advanceTimersByTime(600)
  expect(page.emitted('save')).toEqual([[[[0, '#0000ff'], [56, '#00ff00'], [70, '#ff0000']]]])
  vi.useRealTimers()
})

test('a change sends all settings, and a refused one goes back', async () => {
  const setLighting = vi.fn(async () => {}), api = { ...demoApi(0), setLighting }
  put(api, 'state', await api.getState())
  const page = mount(KeyboardView, { global: { provide: { [apiKey as symbol]: api }, stubs: { RouterLink: true } } })
  expect(page.find('input[type=color]').exists()).toBe(false)
  await page.findAll('input[type=radio]')[1]!.trigger('change')
  await flushPromises()
  await page.get('input[type=range]').setValue(40)
  await page.findAll('input[type=color]')[1]!.setValue('#123456')
  await flushPromises()
  expect(setLighting).toHaveBeenLastCalledWith(expect.objectContaining({ enabled: true, source: 'cpu', brightness: 40, own: true, ranges: expect.arrayContaining([[50, '#123456']]) }))

  setLighting.mockRejectedValueOnce(new ApiError('failed', 'No.'))
  const smooth = page.findAll<HTMLInputElement>('input[role=switch]')[1]!
  await smooth.setValue(false)
  await flushPromises()
  expect([smooth.element.checked, page.get('.error').text()]).toEqual([true, 'The change was not saved. No.'])
  page.unmount()
})

test('only a keyboard with separate lights offers both chips', async () => {
  const setLighting = vi.fn(async () => {}), api = { ...demoApi(0), setLighting }
  const { engine } = await api.getState()
  const seen = async (splits: boolean) => {
    put(api, 'state', { engine: { ...engine!, lighting: { ...engine!.lighting, source: 'auto', splits } } })
    const page = mount(KeyboardView, { global: { provide: { [apiKey as symbol]: api }, stubs: { RouterLink: true } } })
    await flushPromises()
    const menu = page.getComponent(SelectMenu)
    const shown = [menu.props('value'), menu.props('options').map(({ value }) => value).join()]
    page.unmount()
    return shown
  }
  expect([await seen(true), await seen(false)]).toEqual([['auto', 'auto,cpu,gpu'], ['cpu', 'cpu,gpu']])
  expect(setLighting).not.toHaveBeenCalled()
})

test('both chips lead only while the GPU is on', () => {
  const names = (source: 'cpu' | 'gpu' | 'auto', gpu: number | null) => leaders(source, 60, gpu).map(({ chip }) => chip).join()
  expect([names('auto', 50), names('auto', null), names('cpu', 50), names('gpu', null)]).toEqual(['CPU,GPU', 'CPU', 'CPU', 'GPU'])
})
