<script setup lang="ts">
import { computed, ref } from 'vue'
import { useApi } from '../api/api'
import EngineNotice from '../fans/EngineNotice.vue'
import PresetTile from '../fans/PresetTile.vue'
import { useEngine } from '../fans/useEngine'
import ConfirmDialog from '../ui/ConfirmDialog.vue'

const api = useApi()
const { loading, last, usable } = useEngine()
const groups = computed(() => [
  { title: 'Built-in', presets: last.value?.presets.filter(({ builtin }) => builtin) ?? [] },
  { title: 'Yours', presets: last.value?.presets.filter(({ builtin }) => !builtin) ?? [] },
])
const removing = ref('')
const asking = ref(false)
function ask(name: string) {
  removing.value = name
  asking.value = true
}
</script>

<template>
  <div class="page">
    <h2 class="sr-only">Presets</h2>
    <EngineNotice />
    <p class="muted">A preset runs the fans at fixed speeds, in Manual mode.</p>
    <section v-for="{ title, presets } in groups" :key="title" class="group" :aria-label="title">
      <h3>{{ title }}</h3>
      <div v-if="loading" class="grid" aria-hidden="true"><div v-for="n in 4" :key="n" class="tile skeleton" /></div>
      <div v-else-if="presets.length" class="grid">
        <PresetTile v-for="preset in presets" :key="preset.name" :preset="preset" :active="usable && last?.preset === preset.name" :disabled="!usable" @remove="ask(preset.name)" />
      </div>
      <p v-else-if="title === 'Yours' && last" class="muted">None yet. Set the speeds under Manual on <RouterLink to="/fans">Fans</RouterLink>, then press Save as preset.</p>
      <p v-else class="muted">Shown when the fan engine answers.</p>
    </section>
    <ConfirmDialog v-model:open="asking" :title="`Delete ${removing}?`" action="Delete" :work="() => api.deletePreset(removing)">The fans keep their speed.</ConfirmDialog>
  </div>
</template>

<style scoped>
.group { display: grid; grid-template-columns: minmax(0, 1fr); gap: 8px; }
</style>
