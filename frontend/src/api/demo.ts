import { DEMO_HISTORY } from './demo-history'
import { DEFAULT_GAUGE } from '../gauge/gauge-colors'
import type { Api, AppState, EngineState, Events, HardwareReport, Mcp, Preset, Settings } from './api'
import { ApiError } from './host'

export type DemoCase = 'fans' | 'missing' | 'starting' | 'hot'

const LEVELS = { Silent: 30, Balanced: 50, Performance: 75, Turbo: 100 }
const MAX_RPM = 6300

const REPORT: HardwareReport = {
  model: 'ASUSTeK COMPUTER INC. ROG Zephyrus G14 GA401IV', bios: 'GA401IV.219', driver: true, fans: 2, error: '',
  answers: [{ name: 'Driver folder', raw: 'asussci2.inf_amd64_1a2b3c4d5e6f7a8b' }, { name: 'Fan count', raw: '2' }, { name: 'CPU temperature', raw: '58' }, { name: 'Fan 1 RPM', raw: '2520' }, { name: 'Fan 2 RPM', raw: '2650' }],
}

const sampleMcp = (): Mcp => ({
  enabled: false, running: false, error: '', url: 'http://127.0.0.1:26514/mcp',
  categories: [
    { id: 'read', title: 'Read', hint: 'See temperature, fans and settings. Changes nothing.', on: true, tools: [{ name: 'get_fans', title: 'Fans now', on: true }, { name: 'get_fan_settings', title: 'Settings', on: true }] },
    { id: 'control', title: 'Control fans', hint: 'Change mode, speed and preset.', on: false, tools: [{ name: 'set_fan_mode', title: 'Set the mode', on: true }, { name: 'set_fan_speed', title: 'Set a speed', on: false }, { name: 'apply_fan_preset', title: 'Use a preset', on: true }] },
  ],
})

/** Sample data for `pnpm dev`. `?demo=missing`, `starting` or `hot` shows the other states. */
export function demoApi(delay = 150, sample = (new URLSearchParams(location.search).get('demo') ?? 'fans') as DemoCase): Api {
  const handlers = new Set<(data: AppState) => void>(), mcpHandlers = new Set<(data: Mcp) => void>()
  let mcp = sampleMcp()
  function showMcp(next: Partial<Mcp>) {
    mcp = { ...mcp, ...next }
    mcpHandlers.forEach((handler) => handler(mcp))
  }
  const builtin = Object.entries(LEVELS).map(([name, pct]): Preset => ({ name, speeds: [pct, pct], builtin: true }))
  let engine: EngineState = {
    ready: true, error: '', mode: 'automatic', preset: null, temp: 58, gpuTemp: 52, hasGpuSensor: true,
    fans: [{ rpm: 2520, pct: 40, estimated: true }, { rpm: 2650, pct: 42, estimated: true }],
    heatGuard: false, curve: [[40, 20], [60, 50], [80, 100]], presets: [...builtin, { name: 'Late evening', speeds: [35, 25], builtin: false }],
    pollMs: 2000, minRpm: 3000, maxRpm: MAX_RPM, detecting: null,
    lighting: { enabled: true, source: 'cpu', transition: true, brightness: 80, own: false, gauge: DEFAULT_GAUGE, ranges: [[0, '#0050ff'], [50, '#00ff40'], [65, '#ffd000'], [75, '#ff5000'], [85, '#ff0000']], error: '', splits: false },
  }
  if (sample === 'starting') engine = { ...engine, ready: false, error: 'Fan control unavailable (fan count -1)', temp: null, gpuTemp: null, fans: [], presets: [] }
  if (sample === 'hot') engine = { ...engine, mode: 'manual', temp: 92, gpuTemp: 84, heatGuard: true, fans: engine.fans.map(() => ({ rpm: MAX_RPM, pct: 100, estimated: false })) }
  let detection: ReturnType<typeof setTimeout> | undefined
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
    getHistory: async () => { await wait(); return engine.ready ? DEMO_HISTORY : [] },
    getReport: async () => { await wait(); if (sample === 'missing') throw new ApiError('offline', 'The fan engine is not running.'); return sample === 'starting' ? { ...REPORT, driver: false, fans: 0, answers: [], error: engine.error } : REPORT },
    setMode: async (mode) => { await reach(); show({ mode, preset: null, fans: engine.fans.map((fan) => ({ ...fan, estimated: mode === 'automatic' })) }) },
    setSpeed: async (fan, pct) => { await reach(); run(engine.fans.map((one, n) => n === fan ? pct : one.pct), null) },
    applyPreset: async (name) => { await reach(); run(engine.presets.find((preset) => preset.name === name)!.speeds, name) },
    savePreset: async (name, speeds) => { await reach(); show({ presets: [...engine.presets.filter((preset) => preset.name !== name), { name, speeds, builtin: false }] }) },
    deletePreset: async (name) => { await reach(); show({ presets: engine.presets.filter((preset) => preset.name !== name) }) },
    setCurve: async (curve) => { await reach(); show({ curve }) },
    setPoll: async (pollMs) => { await reach(); show({ pollMs }) },
    setLighting: async (lighting) => { await reach(); show({ lighting }) },
    setRpmRange: async (minRpm, maxRpm) => { await reach(); show({ minRpm, maxRpm }) },
    detectRpm: async (on) => {
      await reach()
      clearTimeout(detection)
      const speedOf = (pct: number, estimated: boolean) => engine.fans.map((fan) => ({ ...fan, rpm: Math.round(pct * MAX_RPM / 100), pct, estimated }))
      if (!on) return show({ detecting: null, fans: speedOf(40, true) })
      show({ detecting: 'lowest', fans: speedOf(40, true) })
      detection = setTimeout(() => {
        show({ detecting: 'highest', fans: speedOf(100, false) })
        detection = setTimeout(() => show({ detecting: null, fans: speedOf(40, true), minRpm: 2500, maxRpm: 6400 }), 4000)
      }, 4000)
    },
    getSettings: async () => { await wait(); return settings },
    saveSettings: async (next) => { await wait(); settings = next },
    getVersion: async () => { await wait(); return '0.1.1' },
    checkUpdate: async () => { await wait(); return { latest: '0.2.0', newer: true } },
    openRelease: async () => { await wait() },
    getMcp: async () => { await wait(); return mcp },
    setMcp: async (on) => { await wait(); showMcp({ enabled: on, running: on }) },
    setMcpCategory: async (id, on) => { await wait(); showMcp({ categories: mcp.categories.map((one) => one.id === id ? { ...one, on } : one) }) },
    setMcpTool: async (name, on) => { await wait(); showMcp({ categories: mcp.categories.map((one) => ({ ...one, tools: one.tools.map((tool) => tool.name === name ? { ...tool, on } : tool) })) }) },
    copyMcp: async () => { await wait() },
    newMcpKey: async () => { await wait() },
    on: (event, handler) => {
      if (event === 'history') return () => {}
      const group = (event === 'mcp' ? mcpHandlers : handlers) as Set<(data: Events[typeof event]) => void>
      group.add(handler)
      return () => { group.delete(handler) }
    },
  }
}
