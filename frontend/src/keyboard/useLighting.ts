import { computed, ref } from 'vue'
import { useApi } from '../api/api'
import type { Lighting } from '../api/api'
import { throttle } from '../fans/throttle'
import { useEngine } from '../fans/useEngine'
import { change } from '../lib/data'
import { errorText } from '../lib/format'

/** The light settings. Every change is saved at once and goes back when the engine refuses it. */
export function useLighting() {
  const api = useApi()
  const { last } = useEngine()
  const error = ref('')
  /** Where the user holds the slider, until the engine has it. */
  const held = ref<number>()
  const light = computed(() => last.value?.lighting)
  /** A keyboard with one light can't show both chips, so it follows the CPU. */
  const source = computed(() => light.value?.source === 'auto' && !light.value.splits ? 'cpu' : light.value?.source ?? 'cpu')

  async function save(part: Partial<Lighting>) {
    if (!light.value) return
    const next = { ...light.value, ...part }
    error.value = ''
    try {
      await change(api, 'state', ({ engine }) => ({ engine: engine && { ...engine, lighting: { ...engine.lighting, ...part } } }), () => api.setLighting(next))
    } catch (caught) { error.value = errorText(caught) }
  }
  const send = throttle(async (brightness: number) => {
    await save({ brightness })
    if (held.value === brightness) held.value = undefined
  })
  const brightness = computed({
    get: () => held.value ?? light.value?.brightness ?? 0,
    set: (value) => { held.value = value; send(value) },
  })
  return { light, source, brightness, error, save }
}
