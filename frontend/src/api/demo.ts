import type { Api, AppState, EngineState, Events, Preset, Settings } from './api'
import { ApiError } from './host'

export type DemoCase = 'fans' | 'missing' | 'starting' | 'hot'

const LEVELS = { Silent: 30, Balanced: 50, Performance: 75, Turbo: 100 }
const MAX_RPM = 6300

/** Sample data for `pnpm dev`. `?demo=missing`, `starting` or `hot` shows the other states. */
export function demoApi(delay = 150, sample = (new URLSearchParams(location.search).get('demo') ?? 'fans') as DemoCase): Api {
  const handlers = new Set<(data: AppState) => void>()
  const builtin = Object.entries(LEVELS).map(([name, pct]): Preset => ({ name, speeds: [pct, pct], builtin: true }))
  let engine: EngineState = {
    ready: true, error: '', mode: 'automatic', preset: null, temp: 58,
    fans: [{ rpm: 2520, pct: 40, estimated: true }, { rpm: 2650, pct: 42, estimated: true }],
    heatGuard: false, curve: [[40, 20], [60, 50], [80, 100]], presets: [...builtin, { name: 'Late evening', speeds: [35, 25], builtin: false }],
    pollMs: 2000, maxRpm: MAX_RPM,
  }
  if (sample === 'starting') engine = { ...engine, ready: false, error: 'Fan control unavailable (fan count -1)', temp: null, fans: [], presets: [] }
  if (sample === 'hot') engine = { ...engine, mode: 'manual', temp: 92, heatGuard: true, fans: engine.fans.map(() => ({ rpm: MAX_RPM, pct: 100, estimated: false })) }
  let settings: Settings = { autostart: true }

  const state = (): AppState => ({ engine: sample === 'missing' ? null : engine })
  const wait = () => new Promise((resolve) => setTimeout(resolve, delay))
  function show(next: Partial<EngineState>) {
    engine = { ...engine, ...next }
    handlers.forEach((handler) => handler(state()))
  }
  async function reach() {
    await wait()
    if (sample === 'missing') throw new ApiError('offline', 'The fan engine is not running.')
    if (!engine.ready) throw new ApiError('busy', 'The fan driver is not ready yet.')
  }
  const run = (speeds: number[], preset: string | null) => show({ mode: 'manual', preset, fans: speeds.map((pct) => ({ rpm: Math.round(pct * MAX_RPM / 100), pct, estimated: false })) })

  if (delay) setInterval(() => {
    if (engine.ready) show({ temp: (sample === 'hot' ? 90 : 58) + Math.round(6 * Math.sin(Date.now() / 20_000)), fans: engine.fans.map((fan, n) => ({ ...fan, rpm: Math.round(fan.pct * MAX_RPM / 100 + 60 * Math.sin(Date.now() / 7000 + n)) })) })
  }, 2000)

  return {
    getState: async () => { await wait(); return state() },
    setMode: async (mode) => { await reach(); show({ mode, preset: null, fans: engine.fans.map((fan) => ({ ...fan, estimated: mode === 'automatic' })) }) },
    setSpeed: async (fan, pct) => { await reach(); run(engine.fans.map((one, n) => n === fan ? pct : one.pct), null) },
    applyPreset: async (name) => { await reach(); run(engine.presets.find((preset) => preset.name === name)!.speeds, name) },
    savePreset: async (name, speeds) => { await reach(); show({ presets: [...engine.presets.filter((preset) => preset.name !== name), { name, speeds, builtin: false }] }) },
    deletePreset: async (name) => { await reach(); show({ presets: engine.presets.filter((preset) => preset.name !== name) }) },
    setCurve: async (curve) => { await reach(); show({ curve }) },
    setPoll: async (pollMs) => { await reach(); show({ pollMs }) },
    setMaxRpm: async (maxRpm) => { await reach(); show({ maxRpm }) },
    getSettings: async () => { await wait(); return settings },
    saveSettings: async (next) => { await wait(); settings = next },
    on: (_event, handler) => {
      const listener = handler as (data: Events['state']) => void
      handlers.add(listener)
      return () => { handlers.delete(listener) }
    },
  }
}
