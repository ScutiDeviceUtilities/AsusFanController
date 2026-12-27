<script setup lang="ts">
import { computed, ref } from 'vue'
import EngineNotice from '../fans/EngineNotice.vue'
import HistoryPanel from '../fans/HistoryPanel.vue'
import ModeTabs from '../fans/ModeTabs.vue'
import { useEngine } from '../fans/useEngine'
import { DEFAULT_GAUGE } from '../gauge/gauge-colors'
import SpeedDial from '../gauge/SpeedDial.vue'
import { percent } from '../lib/units'

const { loading, engine, last, usable } = useEngine()
const tab = ref()
const chips = computed(() => [
  { name: 'CPU', temp: engine.value?.temp ?? null, none: '–' },
  { name: 'GPU', temp: engine.value?.gpuTemp ?? null, none: usable.value && engine.value!.hasGpuSensor ? 'Off' : '–' },
].map((chip, index) => {
  const fan = usable.value ? engine.value!.fans[index] : undefined
  return { ...chip, rpm: fan?.rpm, speed: fan && `${fan.estimated ? 'about ' : ''}${percent(fan.pct)}` }
}))
</script>

<template>
  <div class="page">
    <h2 class="sr-only">Fans</h2>
    <EngineNotice />
    <!-- The curve editor is as tall as the dial and a graph together. -->
    <div class="board" :class="{ tall: tab === 'custom' }">
      <SpeedDial class="at-dial" :chips="chips" :colors="last?.lighting.gauge ?? DEFAULT_GAUGE" :max-rpm="last?.maxRpm ?? 6300" :loading="loading" />
      <ModeTabs v-if="last" class="at-modes" :engine="last" :disabled="!usable" @tab="tab = $event" />
      <div v-else-if="loading" class="skeleton at-modes control-room" aria-hidden="true" />
      <HistoryPanel :poll-ms="last?.pollMs ?? 2000" />
    </div>
  </div>
</template>

<style scoped>
.board { display: grid; grid-template-columns: minmax(0, 1fr); gap: var(--gap); }
.control-room { min-height: 190px; }
@media (min-width: 1000px) {
  .board { grid-template: "dial modes" auto "dial heat" 1fr "speed speed" auto / minmax(0, 1.25fr) minmax(0, 1fr); }
  .board.tall { grid-template: "dial modes" auto "heat modes" 1fr "speed speed" auto / minmax(0, 1fr) minmax(0, 1fr); }
  .at-dial { grid-area: dial; }
  .at-modes { grid-area: modes; }
  .board :deep(.at-heat) { grid-area: heat; }
  .board :deep(.at-speed) { grid-area: speed; }
}
</style>
