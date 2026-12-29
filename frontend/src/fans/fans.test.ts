import { flushPromises, mount } from '@vue/test-utils'
import { nextTick } from 'vue'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { apiKey } from '../api/api'
import type { Api, CurvePoint, EngineState } from '../api/api'
import { demoApi } from '../api/demo'
import { clearData, put } from '../lib/data'
import SettingsView from '../views/SettingsView.vue'
import CurveEditor from './CurveEditor.vue'
import FanControlDialog from './FanControlDialog.vue'
import ManualPanel from './ManualPanel.vue'
import { addBetween, addPoint, cleaned, movePoint, removePoint, speedAt } from './curve-points'
import { reportText } from './report-text'
import { throttle } from './throttle'

// jsdom does not open dialogs. This must exist before dialog-motion.ts wraps it.
vi.hoisted(() => {
  HTMLDialogElement.prototype.showModal = function () { this.setAttribute('open', '') }
  HTMLDialogElement.prototype.close = function () {
    this.removeAttribute('open')
    this.dispatchEvent(new Event('close'))
  }
})

globalThis.ResizeObserver ??= class { observe() {} unobserve() {} disconnect() {} }
const CURVE: CurvePoint[] = [[40, 20], [60, 50], [80, 100]]

beforeEach(() => { clearData(); vi.useFakeTimers() })
afterEach(() => { vi.useRealTimers() })

async function sample(): Promise<EngineState> {
  const answer = demoApi(0).getState()
  await vi.advanceTimersByTimeAsync(1)
  return (await answer).engine!
}

test('curve changes always give what the engine takes', () => {
  expect(movePoint(CURVE, 1, 95, 120)).toEqual([[40, 20], [79, 100], [80, 100]])
  expect(movePoint(CURVE, 1, -5, -5)).toEqual([[40, 20], [41, 0], [80, 100]])
  expect(movePoint([[40, 20], [41, 30], [42, 40]], 1, 90, 35)[1]).toEqual([41, 35])
  expect(addPoint(CURVE, 60, 10)).toBeUndefined()
  expect(addPoint(Array.from({ length: 20 }, (_, n): CurvePoint => [n, n]), 50, 50)).toBeUndefined()
  expect(addBetween(CURVE)).toEqual({ points: [[20, 20], ...CURVE], index: 0 })
  expect(removePoint([[1, 1], [2, 2]], 0)).toHaveLength(2)
  expect(cleaned([[80, 100], [40, 20], [40, 30], [105, 90]])).toEqual([[40, 30], [80, 100], [100, 90]])
  expect(cleaned([[40, 20]]).length).toBeGreaterThan(1)
  expect([10, 50, 60, 95].map((temp) => speedAt(CURVE, temp))).toEqual([20, 35, 50, 100])
})

test('the report names the facts and what an agent needs to help', async () => {
  const answer = demoApi(0).getReport(), engine = await sample()
  const text = reportText(await answer, { ...engine, hasGpuSensor: false, gpuTemp: null })
  expect(text).toContain('Fans: CPU fan, GPU fan')
  expect(text).toContain('GPU: no NVIDIA GPU found')
  expect(text).toContain('CPU fan: 2,520 RPM, 40 % (estimated)')
  expect(text).toContain('Fan count = 2')
})

test('throttle sends the first and the last value', () => {
  const sent: number[] = [], send = throttle((value: number) => sent.push(value), 100)
  ;[1, 2, 3].forEach(send)
  expect(sent).toEqual([1])
  vi.advanceTimersByTime(100)
  expect(sent).toEqual([1, 3])
  vi.advanceTimersByTime(500)
  send(4)
  expect(sent).toEqual([1, 3, 4])
})

test('arrow keys save once after a rest, and at once when the editor closes', async () => {
  const save = vi.fn()
  const page = mount(CurveEditor, { props: { points: CURVE, temp: 50, onSave: save } })
  const point = page.findAll('.point')[1]!
  await point.trigger('keydown', { key: 'ArrowUp' })
  await point.trigger('keydown', { key: 'ArrowRight', shiftKey: true })
  expect(save).not.toHaveBeenCalled()
  vi.advanceTimersByTime(500)
  expect(save.mock.calls).toEqual([[[[40, 20], [65, 51], [80, 100]]]])
  await page.setProps({ points: [[40, 20], [65, 51], [80, 100]] })
  await point.trigger('keydown', { key: 'ArrowDown' })
  page.unmount()
  expect(save).toHaveBeenCalledTimes(2)
})

test('removing a point keeps a key move that was still on its way', async () => {
  const page = mount(CurveEditor, { props: { points: CURVE, temp: null } })
  await page.findAll('.point')[1]!.trigger('keydown', { key: 'ArrowUp' })
  await page.findAll('.point')[0]!.trigger('keydown', { key: 'Delete' })
  expect(page.emitted('save')!.at(-1)).toEqual([[[60, 51], [80, 100]]])
  page.unmount()
})

test('a slider keeps the user\'s value until the engine has caught up', async () => {
  const engine = await sample()
  const setSpeed = vi.fn(async () => {})
  const page = mount(ManualPanel, { props: { engine }, global: { provide: { [apiKey as symbol]: { ...demoApi(0), setSpeed } as Api } } })
  const slider = page.findAll<HTMLInputElement>('input[type=range]')[0]!
  await slider.setValue('80')
  await page.setProps({ engine: { ...engine } })
  expect([slider.element.value, setSpeed.mock.calls]).toEqual(['80', [[0, 80]]])
  vi.advanceTimersByTime(1600)
  await page.setProps({ engine: { ...engine, fans: engine.fans.map((fan) => ({ ...fan, pct: 33 })) } })
  expect(slider.element.value).toBe('33')
  await page.setProps({ engine: { ...engine, heatGuard: true, fans: engine.fans.map((fan) => ({ ...fan, pct: 100 })) } })
  expect(slider.element.value).toBe('33')
  page.unmount()
})

test('on a phone the fan control opens on the mode in use every time', async () => {
  const page = mount(FanControlDialog, { props: { engine: await sample() }, global: { provide: { [apiKey as symbol]: demoApi(0) } }, attachTo: document.body })
  const row = page.get('.list-group button'), chosen = () => page.get('[role=tab][aria-selected=true]').text()
  expect([row.text(), page.find('[role=tab]').exists()]).toEqual(['Fan controlIn use: Automatic (Default)', false])
  await row.trigger('click')
  await page.findAll('[role=tab]')[2]!.trigger('click')
  expect(chosen()).toBe('Manual')
  await page.get('[data-close]').trigger('click')
  await vi.advanceTimersByTimeAsync(1000)
  await row.trigger('click')
  expect(chosen()).toBe('Automatic (Default)')
  page.unmount()
})

test('a detected range replaces an unsaved one', async () => {
  const engine = await sample(), detectRpm = vi.fn(async () => {}), api = { ...demoApi(0), detectRpm }
  put(api, 'state', { engine })
  put(api, 'settings', { autostart: true })
  const page = mount(SettingsView, { global: { provide: { [apiKey as symbol]: api } } })
  await flushPromises()
  const lowest = page.get<HTMLInputElement>('input[placeholder="3000"]'), highest = page.get<HTMLInputElement>('input[placeholder="6300"]')
  await lowest.setValue(5000)
  await page.findAll('button').find((one) => one.text() === 'Detect')!.trigger('click')
  expect(detectRpm).toHaveBeenCalledWith(true)
  put(api, 'state', { engine: { ...engine, detecting: 'highest' } })
  await flushPromises()
  expect([lowest.element.disabled, page.text().includes('Step 2 of 2'), page.findAll('button').some((one) => one.text() === 'Stop')]).toEqual([true, true, true])
  put(api, 'state', { engine: { ...engine, detecting: null, minRpm: 2600, maxRpm: 6700 } })
  await flushPromises()
  expect([lowest.element.value, highest.element.value]).toEqual(['2600', '6700'])
  page.unmount()
})

test('new engine data does not replace what the user is typing in Settings', async () => {
  const engine = await sample(), api = demoApi(0)
  put(api, 'state', { engine })
  put(api, 'settings', { autostart: true })
  const page = mount(SettingsView, { global: { provide: { [apiKey as symbol]: api } } })
  await flushPromises()
  const rpm = page.get<HTMLInputElement>('input[placeholder="6300"]'), poll = page.get<HTMLInputElement>('input[type=range]')
  await rpm.setValue(5000)
  put(api, 'state', { engine: { ...engine, maxRpm: 7000, pollMs: 4000 } })
  await nextTick()
  await nextTick()
  expect([rpm.element.value, poll.element.value]).toEqual(['5000', '4000'])
  page.unmount()
})
