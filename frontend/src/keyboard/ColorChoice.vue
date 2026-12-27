<script setup lang="ts">
import { computed } from 'vue'
import type { Lighting } from '../api/api'
import { colorAt, gradientOf, stepsOf } from '../gauge/gauge-colors'
import { celsius } from '../lib/units'
import SelectMenu from '../ui/SelectMenu.vue'
import { shownColor } from './light-ranges'
import type { leaders } from './light-ranges'

const props = defineProps<{ light: Lighting; source: Lighting['source']; chips: ReturnType<typeof leaders>; disabled?: boolean }>()
const emit = defineEmits<{ save: [part: Partial<Lighting>] }>()
const SOURCES = [{ value: 'cpu', label: 'By CPU temperature' }, { value: 'gpu', label: 'By GPU temperature' }]
const sources = computed(() => props.light.splits ? [{ value: 'auto', label: 'CPU left, GPU right' }, ...SOURCES] : SOURCES)
const CHOICES = [{ own: false, title: 'Same as the gauges', text: 'Changes with them' }, { own: true, title: 'My own colours', text: 'Its own colours and ranges' }]
const at = (temp: number | null) => Math.min(100, Math.max(0, temp ?? 0))
</script>

<template>
  <section class="panel">
    <div class="head">
      <h3>Keyboard colours</h3>
      <SelectMenu class="source" :value="source" label="Follow" :options="sources" :disabled="disabled" @update:value="emit('save', { source: $event as Lighting['source'] })" />
    </div>
    <fieldset class="choice-cards">
      <legend class="sr-only">Keyboard colours</legend>
      <label v-for="{ own, title, text } in CHOICES" :key="title" class="choice-card">
        <input type="radio" name="keyboard-colours" :checked="light.own === own" :disabled="disabled" @change="emit('save', { own })">
        <i :style="{ background: own ? stepsOf(light.ranges) : gradientOf(light.gauge) }" /><strong>{{ title }}</strong><span class="hint">{{ text }}</span>
      </label>
    </fieldset>
    <template v-if="!light.own">
      <div v-for="{ chip, temp } in chips" :key="chip" class="now">
        <div class="bar" aria-hidden="true"><i :style="{ background: gradientOf(light.gauge) }" /><b :style="{ left: `${at(temp)}%`, background: shownColor(colorAt(light.gauge, at(temp))) }" /></div>
        <span class="number">{{ chip }} {{ temp === null ? 'cold' : celsius(temp) }}</span>
      </div>
      <p class="hint">The keyboard has the same blended colour as the ring of the dial. <RouterLink to="/settings">Change the gauge colours</RouterLink></p>
    </template>
  </section>
</template>

<style scoped>
.source { width: 200px; }
.choice-cards { grid-template-columns: repeat(auto-fit, minmax(min(100%, 200px), 1fr)); }
.choice-card { padding: 14px 12px; border: 1px solid transparent; }
.choice-card:has(input:checked) { border-color: var(--accent); }
.choice-card > i { height: 6px; margin-block-end: 10px; border-radius: 999px; }
.now .number { min-width: 9ch; }
.now { display: flex; align-items: center; gap: 24px; min-height: 32px; font-weight: 600; }
.bar { position: relative; flex: 1; height: 6px; margin-inline-start: 10px; }
.bar > i { position: absolute; inset: 0; border-radius: 999px; }
.bar > b { position: absolute; inset-block-start: -8px; width: 22px; height: 22px; translate: -50%; border: 3px solid var(--text); border-radius: 50%; box-shadow: 0 0 0 3px var(--surface); transition: left .8s ease-out; }
</style>
