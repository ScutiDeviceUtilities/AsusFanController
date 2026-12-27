<script setup lang="ts">
import { computed, ref } from 'vue'
import { useApi } from '../api/api'
import type { EngineState, Mode } from '../api/api'
import { errorText } from '../lib/format'
import TabSet from '../ui/TabSet.vue'
import { toast } from '../ui/toast'
import { press } from '../ui/usePress'
import CurvePanel from './CurvePanel.vue'
import ManualPanel from './ManualPanel.vue'
import { MODE_NAMES } from './useEngine'

/** An open tab changes nothing on the fans; the badge names the mode in use. */
const props = defineProps<{ engine: EngineState; disabled?: boolean }>()
const api = useApi()
const TABS = (Object.keys(MODE_NAMES) as Mode[]).map((id) => ({ id, label: MODE_NAMES[id] }))
const chosen = ref<Mode>()
const tab = computed({ get: () => chosen.value ?? props.engine.mode, set: (id) => { chosen.value = id } })

async function use(event: Event, mode: 'automatic' | 'custom') {
  chosen.value = mode
  const result = await press(event.currentTarget as HTMLElement, () => api.setMode(mode))
  if (result && !result.ok) toast(errorText(result.error), 'error')
}
</script>

<template>
  <TabSet v-model="tab" label="Fan modes" :tabs="TABS">
    <template #automatic>
      <div class="mode">
        <p class="muted">The motherboard controls the fans, as without this app.</p>
        <div><button class="primary" type="button" :disabled="disabled || engine.mode === 'automatic'" :data-widest="'Done\nFailed'" @click="use($event, 'automatic')">Use Automatic (Default)</button></div>
      </div>
    </template>
    <template #custom>
      <div class="mode">
        <div><button class="primary" type="button" :disabled="disabled || engine.mode === 'custom'" :data-widest="'Done\nFailed'" @click="use($event, 'custom')">Use this curve</button></div>
        <CurvePanel :engine="engine" :disabled="disabled" />
      </div>
    </template>
    <template #manual><ManualPanel :engine="engine" :disabled="disabled" /></template>
  </TabSet>
</template>

<style scoped>
.mode { display: grid; grid-template-columns: minmax(0, 1fr); gap: 16px; }
</style>
