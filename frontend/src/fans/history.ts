import { shallowRef } from 'vue'
import type { AppState, Reading } from '../api/api'

export const KEEP_S = 600
/** The engine also reports every change; one reading per poll is enough. */
const LEAST_S = .4

/** The last ten minutes. The app records while the page is hidden and sends all of it when the page is back. */
export const history = shallowRef<Reading[]>([])

export function record({ engine }: AppState, at = Date.now() / 1000) {
  if (!engine?.ready || engine.temp === null || at - (history.value.at(-1)?.at ?? 0) < LEAST_S) return
  history.value = [...history.value.filter((reading) => reading.at > at - KEEP_S), { at, temp: engine.temp, gpu: engine.gpuTemp, rpms: engine.fans.map(({ rpm }) => rpm) }]
}
