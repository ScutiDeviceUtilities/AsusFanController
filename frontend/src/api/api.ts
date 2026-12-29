import { inject } from 'vue'
import type { InjectionKey } from 'vue'
import type { Host } from './host'

/** Manual starts by itself, with the first speed or preset. */
export type Mode = 'automatic' | 'custom' | 'manual'
/** `estimated`: the motherboard sets the speed, and the percent comes from the RPM. */
export interface Fan { rpm: number; pct: number; estimated: boolean }
export interface Preset { name: string; speeds: number[]; builtin: boolean }
/** In °C and percent. */
export type CurvePoint = [temp: number, speed: number]

/** First temperature in °C and colour as #rrggbb. A range ends where the next one starts. */
export type LightRange = [start: number, color: string]
export interface Lighting {
  enabled: boolean
  source: 'cpu' | 'gpu' | 'auto'
  /** Fades from one colour to the next. */
  transition: boolean
  brightness: number
  /** The keyboard has its own ranges, not the colours of the gauges. */
  own: boolean
  ranges: LightRange[]
  /** The colours of the gauges, each pure at its temperature and blended in between. */
  gauge: LightRange[]
  /** Why the keyboard did not take the colour. */
  error: string
  /** The keyboard has lights on both halves. Not known, so false, until the light has been on. */
  splits: boolean
}

export interface EngineState {
  /** The fan driver answers. */
  ready: boolean
  error: string
  mode: Mode
  preset: string | null
  /** Of the CPU. The curve follows the hotter of CPU and GPU. */
  temp: number | null
  /** Null while the GPU is off, or without an NVIDIA GPU. */
  gpuTemp: number | null
  hasGpuSensor: boolean
  fans: Fan[]
  /** Too hot in Manual mode: every fan runs at 100 % for now. */
  heatGuard: boolean
  curve: CurvePoint[]
  presets: Preset[]
  pollMs: number
  minRpm: number
  maxRpm: number
  /** The step of the fan speed detection; null while it does not run. */
  detecting: 'lowest' | 'highest' | null
  lighting: Lighting
}
/** `engine` is null while the fan engine is not running. */
export interface AppState { engine: EngineState | null }

export interface Reading { at: number; temp: number; gpu: number | null; rpms: number[] }

export interface HardwareReport {
  model: string
  bios: string
  /** ASUS's fan driver is on this PC. */
  driver: boolean
  fans: number
  error: string
  answers: { name: string; raw: string }[]
}

export interface Settings { autostart: boolean }

export interface Update { latest: string; newer: boolean }

export interface McpTool { name: string; title: string; on: boolean }
export interface McpCategory { id: string; title: string; hint: string; on: boolean; tools: McpTool[] }
export interface Mcp { enabled: boolean; running: boolean; error: string; url: string; categories: McpCategory[] }
export type McpClient = 'claude' | 'codex' | 'json'

/** `history` comes each time the window is shown again. */
export interface Events { state: AppState; history: Reading[]; mcp: Mcp }

export interface Api {
  getState(): Promise<AppState>
  /** The last hour, also from while the page was closed. */
  getHistory(): Promise<Reading[]>
  /** Reads the hardware again; changes nothing. */
  getReport(): Promise<HardwareReport>
  setMode(mode: 'automatic' | 'custom'): Promise<void>
  setSpeed(fan: number, pct: number): Promise<void>
  applyPreset(name: string): Promise<void>
  /** Replaces a saved preset with the same name. */
  savePreset(name: string, speeds: number[]): Promise<void>
  deletePreset(name: string): Promise<void>
  setCurve(points: CurvePoint[]): Promise<void>
  setPoll(ms: number): Promise<void>
  setRpmRange(lowest: number, highest: number): Promise<void>
  /** Starts or stops the detection of the lowest and highest speed. The state shows its progress. */
  detectRpm(on: boolean): Promise<void>
  setLighting(lighting: Lighting): Promise<void>
  getSettings(): Promise<Settings>
  saveSettings(settings: Settings): Promise<void>
  getVersion(): Promise<string>
  /** Asks GitHub for the newest release. */
  checkUpdate(): Promise<Update>
  /** Opens the download page in the user's browser. */
  openRelease(): Promise<void>
  getMcp(): Promise<Mcp>
  setMcp(on: boolean): Promise<void>
  setMcpCategory(category: string, on: boolean): Promise<void>
  setMcpTool(tool: string, on: boolean): Promise<void>
  /** Puts the text with the key on the clipboard; the page never sees the key. */
  copyMcp(client: McpClient): Promise<void>
  newMcpKey(): Promise<void>
  on<N extends keyof Events>(event: N, handler: (data: Events[N]) => void): () => void
}

export function hostApi({ call, on }: Host): Api {
  return {
    getState: () => call('state'),
    getHistory: () => call('history'),
    getReport: () => call('report'),
    setMode: (mode) => call('set_mode', { mode }),
    setSpeed: (fan, pct) => call('set_speed', { fan, pct }),
    applyPreset: (name) => call('apply_preset', { name }),
    savePreset: (name, speeds) => call('save_preset', { name, speeds }),
    deletePreset: (name) => call('delete_preset', { name }),
    setCurve: (points) => call('set_curve', { points }),
    setPoll: (ms) => call('set_poll', { ms }),
    setRpmRange: (lowest, highest) => call('set_rpm_range', { lowest, highest }),
    detectRpm: (enabled) => call('detect_rpm', { on: enabled }),
    setLighting: ({ error: _, splits: _splits, ...lighting }) => call('set_lighting', lighting),
    getSettings: () => call('settings'),
    saveSettings: ({ autostart }) => call('save_settings', { autostart }),
    getVersion: () => call('version'),
    checkUpdate: () => call('check_update'),
    openRelease: () => call('open_release'),
    getMcp: () => call('mcp'),
    setMcp: (enabled) => call('set_mcp', { on: enabled }),
    setMcpCategory: (category, enabled) => call('set_mcp_category', { category, on: enabled }),
    setMcpTool: (tool, enabled) => call('set_mcp_tool', { tool, on: enabled }),
    copyMcp: (client) => call('copy_mcp', { client }),
    newMcpKey: () => call('new_mcp_key'),
    on,
  }
}

export const apiKey: InjectionKey<Api> = Symbol('api')
export const useApi = () => inject(apiKey)!
