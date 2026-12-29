<script setup lang="ts">
import { nextTick, ref, useId, watch } from 'vue'
import { useApi } from '../api/api'
import type { EngineState } from '../api/api'
import { errorText } from '../lib/format'
import { press } from '../ui/usePress'

const props = defineProps<{ detecting: EngineState['detecting']; disabled: boolean; error: string }>()
const lowest = defineModel<number>('lowest', { required: true })
const highest = defineModel<number>('highest', { required: true })
const emit = defineEmits<{ detect: [] }>()

const STEPS = {
  lowest: 'Step 1 of 2: waiting for the lowest speed. This takes up to 2 minutes.',
  highest: 'Step 2 of 2: full speed for up to 30 seconds. The fans get loud.',
}
const api = useApi()
const id = useId()
const button = ref<HTMLButtonElement>()
const failure = ref('')

async function detect(on: boolean) {
  failure.value = ''
  if (on) emit('detect')
  const result = await press(button.value!, () => api.detectRpm(on), { lazy: true, loading: on ? 'Starting' : 'Stopping' })
  if (result && !result.ok) failure.value = errorText(result.error)
}
// Detect and Stop take each other's place.
watch(() => props.detecting, async () => {
  const old = button.value
  if (!old || document.activeElement !== old) return
  await nextTick()
  if (!old.isConnected) button.value?.focus()
})
</script>

<template>
  <div class="field" role="group" :aria-labelledby="`${id}-title`">
    <span :id="`${id}-title`" class="label">Fan speed range, in RPM</span>
    <div class="speeds">
      <div class="field">
        <label :for="`${id}-lowest`" class="hint">Lowest</label>
        <input :id="`${id}-lowest`" v-model.number="lowest" type="number" min="0" max="19500" step="100" inputmode="numeric" placeholder="3000" :disabled="disabled || !!detecting" :aria-invalid="!!error" :aria-describedby="`${id}-hint ${id}-error`">
      </div>
      <div class="field">
        <label :for="`${id}-highest`" class="hint">Highest</label>
        <input :id="`${id}-highest`" v-model.number="highest" type="number" min="1000" max="20000" step="100" inputmode="numeric" placeholder="6300" :disabled="disabled || !!detecting" :aria-invalid="!!error" :aria-describedby="`${id}-hint ${id}-error`">
      </div>
      <button v-if="detecting" key="stop" ref="button" class="secondary" type="button" :disabled="disabled" :data-widest="'Stopping...\nStarting...'" @click="detect(false)">Stop</button>
      <button v-else key="detect" ref="button" class="secondary" type="button" :disabled="disabled" :data-widest="'Stopping...\nStarting...'" @click="detect(true)">Detect</button>
    </div>
    <p :id="`${id}-hint`" class="hint about" role="status">{{ detecting ? STEPS[detecting] : 'The scale on the dial starts and ends here. The percent in Automatic (Default) comes from the highest speed. Detect runs the fans at the laptop\'s own speed, then at full speed, and saves both. Start it while the laptop is cool and idle.' }}</p>
    <p :id="`${id}-error`" class="field-error" role="alert">{{ error || failure }}</p>
  </div>
</template>

<style scoped>
.speeds { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)) auto; align-items: end; gap: 12px; }
.speeds > button { min-height: 36px; }
.about { min-height: 2lh; }
@media (max-width: 767px) { .speeds > button { min-height: 44px; } }
</style>
