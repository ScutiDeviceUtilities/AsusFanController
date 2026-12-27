import { computed, onBeforeUnmount, ref } from 'vue'
import type { LightRange } from '../api/api'
import { sameRanges } from '../keyboard/light-ranges'

const KEYS_REST_MS = 500

/** Colours that move by drag or keys. They are saved when a drag ends, or a moment after the last key. */
export function useMoving(colors: () => LightRange[], moved: (colors: LightRange[], index: number, temp: number) => LightRange[], send: (colors: LightRange[]) => void) {
  const moving = ref<LightRange[]>()
  const shown = computed(() => moving.value ?? colors())
  let resting: ReturnType<typeof setTimeout> | undefined

  const move = (index: number, temp: number) => { moving.value = moved(shown.value, index, temp) }
  function cancel() {
    clearTimeout(resting)
    moving.value = undefined
  }
  function finish() {
    const next = moving.value
    cancel()
    if (next && !sameRanges(next, colors())) send(next)
  }
  function nudge(index: number, temp: number) {
    move(index, temp)
    clearTimeout(resting)
    resting = setTimeout(finish, KEYS_REST_MS)
  }
  function save(next: LightRange[]) {
    cancel()
    send(next)
  }
  onBeforeUnmount(finish)
  return { shown, move, cancel, finish, nudge, save }
}
