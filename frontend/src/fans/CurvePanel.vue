<script setup lang="ts">
import { computed, ref } from 'vue'
import { useApi } from '../api/api'
import type { CurvePoint, EngineState } from '../api/api'
import { change } from '../lib/data'
import { errorText } from '../lib/format'
import CurveEditor from './CurveEditor.vue'
import CurveTable from './CurveTable.vue'
import { cleaned } from './curve-points'

const props = defineProps<{ engine: EngineState; disabled?: boolean }>()
const api = useApi()
/** A curve the engine did not take. It stays on the page, so no work is lost. */
const refused = ref<CurvePoint[]>()
const error = ref('')
const points = computed(() => refused.value ?? cleaned(props.engine.curve))
let last = 0

async function save(next: CurvePoint[]) {
  const mine = ++last
  refused.value = undefined
  error.value = ''
  try {
    await change(api, 'state', ({ engine }) => ({ engine: engine && { ...engine, curve: next } }), () => api.setCurve(next))
  } catch (caught) {
    if (mine !== last) return
    refused.value = next
    error.value = errorText(caught)
  }
}
function undo() {
  refused.value = undefined
  error.value = ''
}
</script>

<template>
  <div class="curve-panel">
    <CurveEditor :points="points" :temp="engine.temp" :disabled="disabled" @save="save" />
    <p class="hint">Drag a point to move it. Double-click an empty place to add one, right-click a point to remove it. Changes are saved at once. The hotter of CPU and GPU counts. The fans never run below 20 % here, and run at 100 % when 90 °C lasts for a few seconds. Short jumps in temperature are ignored, and a higher speed stays for at least 30 seconds.</p>
    <p v-if="error" class="error" role="alert">The curve was not saved. {{ error }} <button class="secondary" type="button" @click="undo">Undo change</button></p>
    <CurveTable :points="points" :disabled="disabled" @save="save" />
  </div>
</template>

<style scoped>
.curve-panel { display: grid; grid-template-columns: minmax(0, 1fr); gap: 12px; }
</style>
