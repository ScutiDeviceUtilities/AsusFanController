import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { hostApi } from './api'
import type { Api } from './api'
import { ApiError, createHost } from './host'
import type { Bridge } from './host'
import methods from './methods.json'

function start() {
  const calls: { id: number; method: string; args: Record<string, unknown> }[] = []
  let reply = (_id: number, _answer: string) => {}, event = (_event: string) => {}
  const bridge: Bridge = {
    call: (id, method, args) => { calls.push({ id, method, args: JSON.parse(args) }) },
    reply: { connect: (handler) => { reply = handler } },
    event: { connect: (handler) => { event = handler } },
  }
  return { host: createHost(bridge), calls, answer: (id: number, value: unknown) => reply(id, JSON.stringify(value)), send: (value: unknown) => event(JSON.stringify(value)) }
}

beforeEach(() => { vi.useFakeTimers() })
afterEach(() => { vi.useRealTimers() })

test('answers reach their own call, also out of order', async () => {
  const { host, calls, answer } = start()
  const first = host.call('state'), second = host.call('settings')
  answer(calls[1]!.id, { ok: 'two' })
  answer(calls[0]!.id, { ok: null })
  answer(99, { ok: 'nobody' })
  expect(await Promise.all([first, second])).toEqual([null, 'two'])
})

test('an error becomes an ApiError with its code', async () => {
  const { host, calls, answer } = start()
  const call = host.call('set_mode')
  answer(calls[0]!.id, { error: { code: 'offline', message: 'Not running.' } })
  const error = await call.catch((caught: ApiError) => caught) as ApiError
  expect(error).toBeInstanceOf(ApiError)
  expect([error.code, error.message]).toEqual(['offline', 'Not running.'])
})

test('a call without an answer fails after 30 s', async () => {
  const { host } = start()
  const lost = host.call('state').catch((error) => error.code)
  await vi.advanceTimersByTimeAsync(31_000)
  expect(await lost).toBe('failed')
})

test('events stop after unsubscribing', () => {
  const { host, send } = start()
  const seen: unknown[] = []
  const stop = host.on('state', (data) => seen.push(data))
  send({ name: 'state', data: 1 })
  send({ name: 'other', data: 2 })
  stop()
  send({ name: 'state', data: 3 })
  expect(seen).toEqual([1])
})

test('every method is sent with exactly the arguments the app knows', () => {
  const { host, calls } = start()
  const { on: _, ...api } = hostApi(host)
  const values: { [name in keyof typeof api]: Parameters<Api[name]> } = {
    getState: [], getHistory: [], getReport: [], setMode: ['custom'], setSpeed: [0, 50], applyPreset: ['a'], savePreset: ['a', [1, 2]], deletePreset: ['a'],
    setCurve: [[[40, 20], [60, 50]]], setPoll: [2000], setRpmRange: [2600, 6300], detectRpm: [true], setLighting: [{ enabled: true, source: 'cpu', transition: true, brightness: 100, own: false, ranges: [[0, '#0050ff']], gauge: [[50, '#00d060']], error: '', splits: false }], getSettings: [], saveSettings: [{ autostart: true }],
    getVersion: [], checkUpdate: [], openRelease: [], getMcp: [], setMcp: [true], setMcpCategory: ['read', true], setMcpTool: ['get_fans', true], copyMcp: ['claude'], newMcpKey: [],
  }
  for (const [name, args] of Object.entries(values)) (api as Record<string, (...args: unknown[]) => Promise<unknown>>)[name]!(...args).catch(() => {})
  expect(Object.fromEntries(calls.map(({ method, args }) => [method, Object.keys(args)]))).toEqual(methods)
})
