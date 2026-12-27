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

export interface EngineState {
  /** The fan driver answers. */
  ready: boolean
  error: string
  mode: Mode
  preset: string | null
  temp: number | null
  fans: Fan[]
  /** Too hot in Manual mode: every fan runs at 100 % for now. */
  heatGuard: boolean
  curve: CurvePoint[]
  presets: Preset[]
  pollMs: number
  maxRpm: number
}
/** `engine` is null while the fan engine is not running. */
export interface AppState { engine: EngineState | null }

export interface Settings { autostart: boolean }

export interface Events { state: AppState }

export interface Api {
  getState(): Promise<AppState>
  setMode(mode: 'automatic' | 'custom'): Promise<void>
  setSpeed(fan: number, pct: number): Promise<void>
  applyPreset(name: string): Promise<void>
  /** Replaces a saved preset with the same name. */
  savePreset(name: string, speeds: number[]): Promise<void>
  deletePreset(name: string): Promise<void>
  setCurve(points: CurvePoint[]): Promise<void>
  setPoll(ms: number): Promise<void>
  setMaxRpm(rpm: number): Promise<void>
  getSettings(): Promise<Settings>
  saveSettings(settings: Settings): Promise<void>
  on<N extends keyof Events>(event: N, handler: (data: Events[N]) => void): () => void
}

export function hostApi({ call, on }: Host): Api {
  return {
    getState: () => call('state'),
    setMode: (mode) => call('set_mode', { mode }),
    setSpeed: (fan, pct) => call('set_speed', { fan, pct }),
    applyPreset: (name) => call('apply_preset', { name }),
    savePreset: (name, speeds) => call('save_preset', { name, speeds }),
    deletePreset: (name) => call('delete_preset', { name }),
    setCurve: (points) => call('set_curve', { points }),
    setPoll: (ms) => call('set_poll', { ms }),
    setMaxRpm: (rpm) => call('set_max_rpm', { rpm }),
    getSettings: () => call('settings'),
    saveSettings: ({ autostart }) => call('save_settings', { autostart }),
    on,
  }
}

export const apiKey: InjectionKey<Api> = Symbol('api')
export const useApi = () => inject(apiKey)!
