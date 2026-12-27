import { computed, shallowRef, watch } from 'vue'
import type { EngineState } from '../api/api'
import { useData } from '../lib/data'

const seen = shallowRef<EngineState>()

export const MODE_NAMES = { automatic: 'Automatic (Default)', custom: 'Automatic (Override)', manual: 'Manual' }
export const inUse = ({ mode, preset }: EngineState) => MODE_NAMES[mode] + (preset ? ` · ${preset}` : '')

/** `engine` is undefined while it is not running. `last` keeps its newest state, so the page keeps its shape. */
export function useEngine() {
  const { data } = useData('state')
  const engine = computed(() => data.value?.engine ?? undefined)
  watch(engine, (now) => { if (now) seen.value = now }, { immediate: true, flush: 'sync' })
  return { loading: computed(() => !data.value), engine, last: computed(() => engine.value ?? seen.value), usable: computed(() => !!engine.value?.ready) }
}
