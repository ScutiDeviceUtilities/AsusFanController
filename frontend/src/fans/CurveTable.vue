<script setup lang="ts">
import { nextTick } from 'vue'
import type { CurvePoint } from '../api/api'
import Icon from '../ui/Icon.vue'
import { addBetween, LEAST, movePoint, removePoint, sameCurve } from './curve-points'

/** The points of the curve as numbers. */
const props = defineProps<{ points: CurvePoint[]; disabled?: boolean }>()
const emit = defineEmits<{ save: [points: CurvePoint[]] }>()
const PARTS = [{ name: 'Temperature', unit: '°C' }, { name: 'Speed', unit: '%' }]

async function set(event: Event, index: number, part: number) {
  const input = event.target as HTMLInputElement, value = input.valueAsNumber
  const [temp, speed] = props.points[index]
  const next = Number.isFinite(value) ? movePoint(props.points, index, part ? temp : value, part ? value : speed) : props.points
  if (!sameCurve(next, props.points)) emit('save', next)
  await nextTick()
  // The value may have been limited, and Vue sees no change then.
  input.value = String(props.points[index]?.[part] ?? '')
}
function add() {
  const added = addBetween(props.points)
  if (added) emit('save', added.points)
}
</script>

<template>
  <div class="curve-table">
    <ol>
      <li v-for="(point, index) in points" :key="index">
        <label v-for="(part, at) in PARTS" :key="part.name" class="input-group">
          <span class="sr-only">{{ part.name }} of point {{ index + 1 }}</span>
          <input type="number" min="0" max="100" inputmode="numeric" :value="point[at]" :disabled="disabled" :aria-label="`${part.name} of point ${index + 1}`" @change="set($event, index, at)">
          <span>{{ part.unit }}</span>
        </label>
        <button class="icon-button" type="button" :disabled="disabled || points.length <= LEAST" :aria-label="`Remove point ${index + 1}`" title="Remove point" @click="emit('save', removePoint(points, index))"><Icon name="trash" /></button>
      </li>
    </ol>
    <button class="secondary" type="button" :disabled="disabled || !addBetween(points)" @click="add">Add point</button>
  </div>
</template>

<style scoped>
.curve-table { display: grid; grid-template-columns: minmax(0, 1fr); justify-items: start; gap: 12px; }
ol { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 240px), 1fr)); gap: 8px 24px; width: 100%; margin: 0; padding: 0; list-style: none; }
li { display: flex; align-items: center; gap: 8px; min-width: 0; }
.input-group { flex: 1; }
.input-group > .sr-only:first-child { border: 0; }
</style>
