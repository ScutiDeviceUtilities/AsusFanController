<script setup lang="ts">
import { computed, ref, watch } from 'vue'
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
const emit = defineEmits<{ tab: [mode: Mode] }>()
const api = useApi()
const TABS = (Object.keys(MODE_NAMES) as Mode[]).map((id) => ({ id, label: MODE_NAMES[id] }))
const chosen = ref<Mode>()
const tab = computed({ get: () => chosen.value ?? props.engine.mode, set: (id) => { chosen.value = id } })
watch(tab, (mode) => emit('tab', mode), { immediate: true })
const inUse = computed(() => MODE_NAMES[props.engine.mode] + (props.engine.preset ? ` · ${props.engine.preset}` : ''))

async function use(event: Event, mode: 'automatic' | 'custom') {
  chosen.value = mode
  const result = await press(event.currentTarget as HTMLElement, () => api.setMode(mode))
  if (result && !result.ok) toast(errorText(result.error), 'error')
}
</script>

<template>
  <section class="panel" aria-label="Fan control">
    <div class="head">
      <h3>Fan control</h3>
      <span class="badge" :class="{ positive: !disabled }"><span class="mode-name">In use: {{ inUse }}</span></span>
    </div>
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
  </section>
</template>

<style scoped>
.mode { display: grid; grid-template-columns: minmax(0, 1fr); gap: 16px; }
.badge { min-width: 0; max-width: 100%; }
.mode-name { min-width: 0; overflow: hidden; text-overflow: ellipsis; }
</style>
