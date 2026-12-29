<script setup lang="ts">
import { computed } from 'vue'
import EngineNotice from '../fans/EngineNotice.vue'
import FanControlDialog from '../fans/FanControlDialog.vue'
import FanControlPanel from '../fans/FanControlPanel.vue'
import HistoryPanel from '../fans/HistoryPanel.vue'
import { useEngine } from '../fans/useEngine'
import { DEFAULT_GAUGE } from '../gauge/gauge-colors'
import SpeedDial from '../gauge/SpeedDial.vue'
import { percent } from '../lib/units'
import { narrow } from '../ui/narrow'

const { loading, engine, last, usable } = useEngine()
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
    <div class="board">
      <SpeedDial :chips="chips" :colors="last?.lighting.gauge ?? DEFAULT_GAUGE" :min-rpm="last?.minRpm ?? 3000" :max-rpm="last?.maxRpm ?? 6300" :loading="loading" />
      <FanControlDialog v-if="narrow && last" :engine="last" :disabled="!usable" />
      <div v-else-if="narrow && loading" class="skeleton control-row" aria-hidden="true" />
      <HistoryPanel :poll-ms="last?.pollMs ?? 2000" />
    </div>
    <FanControlPanel v-if="!narrow && last" :engine="last" :disabled="!usable" />
    <div v-else-if="!narrow && loading" class="skeleton control-room" aria-hidden="true" />
  </div>
</template>

<style scoped>
.board { display: grid; grid-template-columns: minmax(0, 1fr); gap: var(--gap); }
.control-row { min-height: 60px; }
.control-room { min-height: 190px; }
@media (min-width: 1000px) { .board { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
</style>
