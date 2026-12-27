<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import ChartPanel from '../charts/ChartPanel.vue'
import { lastSize, saveSize } from '../lib/last-size'
import { celsius, fanName, rpm } from '../lib/units'
import Icon from '../ui/Icon.vue'
import { history } from './history'
import { SPANS, spanText, spanWords } from './history-view'
import type { Spot } from './history-view'
import HistoryChart from './HistoryChart.vue'
import type { HistoryLine } from './HistoryChart.vue'

defineProps<{ pollMs: number }>()

const DEFAULT_SPAN = 600
const saved = SPANS.indexOf(lastSize('fans.span', DEFAULT_SPAN))
const level = ref(saved < 0 ? SPANS.indexOf(DEFAULT_SPAN) : saved)
watch(level, (next) => saveSize('fans.span', SPANS[next]))
const held = ref<number | null>(null)
const step = ref(60)
const note = computed(() => {
  const marks = history.value.length ? `one mark every ${spanWords(step.value)}` : ''
  // Short beside "Back to now", so that it stays on one line.
  return held.value !== null ? marks.replace('one', 'One') : [`Last ${spanWords(SPANS[level.value])}`, marks].filter(Boolean).join(', ')
})

const newest = computed(() => history.value.at(-1))
const lines = computed((): HistoryLine[] => [
  { index: 0, name: 'CPU', color: 'var(--line-cpu)', fan: false },
  { index: 1, name: 'GPU', color: 'var(--line-gpu)', fan: false },
  ...(newest.value?.rpms ?? []).map((_, fan) => ({ index: fan + 2, name: fanName(fan), color: ['var(--line-cpu-fan)', 'var(--line-gpu-fan)', 'var(--chart-4)'][fan] ?? 'var(--chart-bar)', fan: true })),
])
const hidden = ref<number[]>([])
const swap = (index: number) => { hidden.value = hidden.value.includes(index) ? hidden.value.filter((one) => one !== index) : [...hidden.value, index] }

/** The place under the pointer, else the newest reading. */
const spot = ref<Spot | null>(null)
const values = computed(() => spot.value?.values ?? (newest.value ? [newest.value.temp, newest.value.gpu, ...newest.value.rpms] : []))
function textOf({ index, fan }: HistoryLine) {
  const value = values.value[index]
  return value == null ? 'Off' : fan ? rpm(Math.round(value)) : celsius(Math.round(value))
}
</script>

<template>
  <ChartPanel class="history" title="Temperature and fan speed" :note="note" :empty="!history.length">
    <template #actions>
      <button v-if="held !== null" class="secondary small" type="button" @click="held = null">Back to now</button>
      <div class="zoom" role="group" aria-label="Time in the graph">
        <button class="icon-button" type="button" aria-label="Zoom out" title="Zoom out" :disabled="level === SPANS.length - 1" @click="level++"><Icon name="minus" /></button>
        <output class="number">{{ spanText(SPANS[level]) }}</output>
        <button class="icon-button" type="button" aria-label="Zoom in" title="Zoom in" :disabled="!level" @click="level--"><Icon name="plus" /></button>
      </div>
    </template>
    <div class="body">
      <HistoryChart v-model:level="level" v-model:held="held" :readings="history" :lines="lines.filter(({ index }) => !hidden.includes(index))" :interval="pollMs / 1000" @spot="spot = $event" @step="step = $event" />
      <div class="toggles" role="group" aria-label="Lines in the graph">
        <button v-for="line in lines" :key="line.index" type="button" :aria-pressed="!hidden.includes(line.index)" :title="`${hidden.includes(line.index) ? 'Show' : 'Hide'} ${line.name}`" @click="swap(line.index)">
          <i :style="{ background: hidden.includes(line.index) ? 'var(--free)' : line.color }" /><span class="name">{{ line.name }}</span><strong>{{ textOf(line) }}</strong>
        </button>
      </div>
    </div>
  </ChartPanel>
</template>

<style scoped>
.history :deep(.chart-title) { flex: 1; }
.zoom { display: flex; align-items: center; flex: none; border-radius: var(--radius); background: var(--panel); }
.zoom output { min-width: 6ch; text-align: center; font-weight: 600; }
.body { display: grid; grid-template: minmax(280px, 1fr) auto / minmax(0, 1fr); gap: 16px; }
.toggles { display: grid; grid-template-columns: repeat(auto-fit, minmax(106px, 1fr)); gap: 8px; }
.toggles button { display: grid; grid-template-columns: auto minmax(0, 1fr); align-items: center; gap: 2px 8px; min-height: 52px; padding: 8px 10px; text-align: start; border-radius: var(--radius); background: var(--panel); }
.toggles button:hover { background: var(--hover); }
.toggles i { width: 12px; height: 4px; border-radius: 999px; }
.name { overflow: hidden; color: var(--muted); text-overflow: ellipsis; white-space: nowrap; }
.toggles strong { grid-column: 2; font-variant-numeric: tabular-nums; white-space: nowrap; }
.toggles [aria-pressed=false] { color: var(--muted); }
.toggles [aria-pressed=false] strong { font-weight: 400; }
@media (max-width: 767px) {
  .history :deep(header) { flex-wrap: wrap; }
  .history :deep(.chart-title) { flex-basis: 100%; }
  .zoom { margin-inline-start: auto; }
}
</style>
