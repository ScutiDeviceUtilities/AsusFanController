<script setup lang="ts">
import { computed } from 'vue'
import FigureCard from '../charts/FigureCard.vue'
import MiniRing from '../charts/MiniRing.vue'
import EngineNotice from '../fans/EngineNotice.vue'
import HistoryPanel from '../fans/HistoryPanel.vue'
import ModeTabs from '../fans/ModeTabs.vue'
import { useEngine } from '../fans/useEngine'
import { useLastCount } from '../lib/last-size'
import { celsius, percent, rpm } from '../lib/units'

const HOT = 90
const { loading, engine, last, usable } = useEngine()
const temp = computed(() => engine.value?.temp ?? null)
const known = computed(() => last.value?.fans.length)
const count = useLastCount('fans', () => known.value || undefined, 2)
const fans = computed(() => Array.from({ length: count.value }, (_, index) => usable.value ? engine.value!.fans[index] : undefined))
</script>

<template>
  <div class="page">
    <h2 class="sr-only">Fans</h2>
    <EngineNotice />
    <div class="grid figures">
      <FigureCard label="CPU temperature" graph="beside" :value="temp === null ? undefined : celsius(temp)" :loading="loading" :detail="temp === null ? 'No reading' : temp >= HOT ? 'Very hot' : 'Now'">
        <MiniRing :label="temp === null ? 'Temperature not known' : `${celsius(temp)} of 100 °C`" :share="temp === null ? null : temp / 100" :color="temp !== null && temp >= HOT ? 'var(--chart-bad)' : 'var(--chart-2)'" />
      </FigureCard>
      <FigureCard v-for="(fan, index) in fans" :key="index" :label="`Fan ${index + 1}`" graph="beside" :value="fan && `${fan.estimated ? 'about ' : ''}${percent(fan.pct)}`" :loading="loading" :detail="fan ? rpm(fan.rpm) : 'No reading'">
        <MiniRing :label="fan ? `Fan ${index + 1} at ${fan.estimated ? 'about ' : ''}${percent(fan.pct)}` : 'Speed not known'" :share="fan ? fan.pct / 100 : null" />
      </FigureCard>
    </div>
    <ModeTabs v-if="last" :engine="last" :disabled="!usable" />
    <div v-else-if="loading" class="skeleton control-room" aria-hidden="true" />
    <HistoryPanel :poll-ms="last?.pollMs ?? 2000" />
  </div>
</template>

<style scoped>
.figures { grid-template-columns: repeat(auto-fit, minmax(min(100%, 280px), 1fr)); }
.figures :deep(.figure-value) { font-size: 32px; }
.figures :deep(.mini-ring) { width: 80px; }
.control-room { min-height: 190px; }
</style>
