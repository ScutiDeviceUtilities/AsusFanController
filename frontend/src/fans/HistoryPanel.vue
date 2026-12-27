<script setup lang="ts">
import { computed, ref } from 'vue'
import ChartPanel from '../charts/ChartPanel.vue'
import LineToggles from '../charts/LineToggles.vue'
import PowerChart from '../charts/PowerChart.vue'
import type { TimeLine } from '../charts/PowerChart.vue'
import { COLORS } from '../charts/series'
import { celsius, rpm } from '../lib/units'
import { history, KEEP_S } from './history'

const props = defineProps<{ pollMs: number }>()
const hidden = ref<string[]>([])
const interval = computed(() => props.pollMs / 1000)

const lineOf = (id: string, name: string, color: string, points: TimeLine['points']): TimeLine => ({ id, name, color, points, estimates: [], forecast: [] })
const temperature = computed(() => [lineOf('temp', 'CPU', COLORS[1], history.value.map(({ at, temp }) => [at, temp]))])
const fans = computed(() => (history.value.at(-1)?.rpms ?? []).map((_, fan) =>
  lineOf(`fan${fan}`, `Fan ${fan + 1}`, COLORS[[0, 2, 3, 4, 5][fan]] ?? 'var(--chart-bar)', history.value.flatMap(({ at, rpms }): TimeLine['points'] => fan in rpms ? [[at, rpms[fan]]] : []))))
const shown = computed(() => fans.value.filter(({ id }) => !hidden.value.includes(id)))
</script>

<template>
  <div class="grid wide history">
    <ChartPanel title="Temperature" icon="pulse" note="Last 10 minutes" :empty="!history.length">
      <PowerChart label="CPU temperature" :lines="temperature" :span="KEEP_S" :interval="interval" :format="celsius" :least="100" />
    </ChartPanel>
    <ChartPanel title="Fan speed" icon="fan" note="Last 10 minutes" :empty="!history.length">
      <div class="fan-lines">
        <LineToggles v-if="fans.length > 1" v-model:hidden="hidden" :lines="fans" />
        <PowerChart label="Fan speed" :lines="shown" :span="KEEP_S" :interval="interval" :format="rpm" :least="1000" />
      </div>
    </ChartPanel>
  </div>
</template>

<style scoped>
.history { align-items: stretch; }
.fan-lines { display: grid; grid-template-columns: minmax(0, 1fr); gap: 12px; align-content: start; }
</style>
