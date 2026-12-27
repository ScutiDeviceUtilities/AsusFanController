<script setup lang="ts">
import { computed, ref } from 'vue'
import ChartPanel from '../charts/ChartPanel.vue'
import LineToggles from '../charts/LineToggles.vue'
import PowerChart from '../charts/PowerChart.vue'
import type { TimeLine } from '../charts/PowerChart.vue'
import { COLORS } from '../charts/series'
import { celsius, fanName, rpm } from '../lib/units'
import { history, KEEP_S } from './history'

const props = defineProps<{ pollMs: number }>()
const hidden = ref<string[]>([])
const interval = computed(() => props.pollMs / 1000)

const lineOf = (id: string, name: string, color: string, points: TimeLine['points']): TimeLine => ({ id, name, color, points, estimates: [], forecast: [] })
const temperature = computed(() => [
  lineOf('cpu', 'CPU', COLORS[1], history.value.map(({ at, temp }) => [at, temp])),
  lineOf('gpu', 'GPU', COLORS[2], history.value.flatMap(({ at, gpu }): TimeLine['points'] => gpu === null ? [] : [[at, gpu]])),
])
// A fan has the colour of the chip it cools.
const fans = computed(() => (history.value.at(-1)?.rpms ?? []).map((_, fan) =>
  ({ ...lineOf(`fan${fan}`, fanName(fan), COLORS[[1, 2, 0, 3, 4][fan]] ?? 'var(--chart-bar)', history.value.flatMap(({ at, rpms }): TimeLine['points'] => fan in rpms ? [[at, rpms[fan]]] : [])), right: true })))
const lines = computed(() => [...temperature.value, ...fans.value])
const shown = computed(() => lines.value.filter(({ id }) => !hidden.value.includes(id)))
</script>

<template>
  <ChartPanel class="history" title="Temperature and fan speed" icon="pulse" note="Last 10 minutes" :empty="!history.length">
    <div class="lines">
      <LineToggles v-model:hidden="hidden" :lines="lines" />
      <PowerChart label="Temperature and fan speed" :lines="shown" :span="KEEP_S" :interval="interval" :format="celsius" :least="100" :right="{ format: rpm, least: 1000 }" />
    </div>
  </ChartPanel>
</template>

<style scoped>
.lines { display: grid; grid-template: auto minmax(280px, 1fr) / minmax(0, 1fr); gap: 12px; }
.lines > .moving-chart { height: auto; }
</style>
