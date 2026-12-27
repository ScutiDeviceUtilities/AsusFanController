<script setup lang="ts">
import { computed, ref } from 'vue'
import type { LightRange } from '../api/api'
import { celsius } from '../lib/units'
import { arcOf, pointAt, tempAt } from './gauge'
import { HIGHEST, shownColor } from './light-ranges'

/** `move` comes on every step of a drag, `done` when it ends. */
const props = defineProps<{ ranges: LightRange[]; current: number; temp: number | null; chip: string; disabled?: boolean }>()
const emit = defineEmits<{ move: [index: number, start: number]; done: []; cancel: []; nudge: [index: number, start: number]; pick: [index: number] }>()

const GAP = 1.4
const LABEL_ROOM = 6

const svg = ref<SVGSVGElement>()
const drag = ref<{ index: number; off: number }>()
const active = ref<number>()
const now = computed(() => props.temp === null ? undefined : Math.min(HIGHEST, Math.max(0, props.temp)))
const parts = computed(() => props.ranges.map(([start, color], index) => {
  const end = props.ranges[index + 1]?.[0] ?? HIGHEST, room = Math.min(GAP, (end - start) / 4)
  return { path: arcOf(start + (index ? room : 0), end - (index < props.ranges.length - 1 ? room : 0)), color: shownColor(color) }
}))
/** Handles close together show one number, or the one in use. */
const labels = computed(() => {
  let last = -Infinity
  return props.ranges.map(([start], index) => {
    const held = active.value === undefined ? undefined : props.ranges[active.value]?.[0]
    const free = index === active.value || start - last >= LABEL_ROOM && (held === undefined || Math.abs(held - start) >= LABEL_ROOM)
    if (index && free) last = start
    return index > 0 && free
  })
})

function under(event: PointerEvent) {
  const box = svg.value!.getBoundingClientRect(), scale = svg.value!.viewBox.baseVal.width / box.width
  return tempAt((event.clientX - box.left) * scale, (event.clientY - box.top) * scale)
}
function down(event: PointerEvent, index: number) {
  if (props.disabled || event.button) return
  ;(event.currentTarget as Element).setPointerCapture(event.pointerId)
  active.value = index
  drag.value = { index, off: props.ranges[index][0] - under(event) }
}
function track(event: PointerEvent) {
  if (drag.value) emit('move', drag.value.index, under(event) + drag.value.off)
}
function up() {
  if (!drag.value) return
  drag.value = undefined
  emit('done')
}
function cancel() {
  drag.value = undefined
  emit('cancel')
}
function leave() {
  active.value = undefined
  if (!drag.value) emit('done')
}

const STEPS: Record<string, number> = { ArrowLeft: -1, ArrowDown: -1, ArrowRight: 1, ArrowUp: 1, PageDown: -10, PageUp: 10 }
function key(event: KeyboardEvent, index: number) {
  const step = STEPS[event.key]
  if (!step || props.disabled || drag.value) return
  event.preventDefault()
  emit('nudge', index, props.ranges[index][0] + step * (event.shiftKey ? 5 : 1))
}
</script>

<template>
  <svg ref="svg" class="light-gauge" :class="{ disabled }" viewBox="0 0 300 160" role="group" aria-label="Temperature colours. The arrow keys move a handle by 1 degree, with Shift by 5.">
    <g aria-hidden="true">
      <path v-for="(part, index) in parts" :key="index" class="part" :class="{ on: now === undefined || index === current }" :d="part.path" :stroke="part.color" @click="disabled || emit('pick', index)" />
      <g v-if="now !== undefined" class="needle" :style="{ rotate: `${now * 1.8}deg` }"><line x1="42" y1="150" x2="54" y2="150" /></g>
      <text class="value" x="150" y="128">{{ temp === null ? '–' : celsius(temp) }}</text>
      <text x="150" y="148">{{ temp === null ? `${chip} not read` : `${chip} now` }}</text>
    </g>
    <template v-for="([start], index) in ranges" :key="index">
      <g v-if="index" class="handle" :class="{ held: drag?.index === index }" role="slider" :tabindex="disabled ? -1 : 0"
        :aria-label="`Start of colour ${index + 1}`" :aria-valuemin="ranges[index - 1][0] + 1" :aria-valuemax="ranges[index + 1] ? ranges[index + 1][0] - 1 : HIGHEST" :aria-valuenow="start" :aria-valuetext="celsius(start)" :aria-disabled="disabled || undefined"
        @pointerdown="down($event, index)" @pointermove="track" @pointerup="up" @pointercancel="cancel" @keydown="key($event, index)" @focus="active = index" @blur="leave">
        <circle class="reach" :cx="pointAt(start).x" :cy="pointAt(start).y" r="15" />
        <circle class="dot" :cx="pointAt(start).x" :cy="pointAt(start).y" r="6" />
        <text v-if="labels[index]" aria-hidden="true" :x="pointAt(start, 139).x" :y="pointAt(start, 139).y + 4">{{ start }}°</text>
      </g>
    </template>
  </svg>
</template>

<style scoped>
.light-gauge { display: block; width: 100%; overflow: visible; user-select: none; }
.disabled { opacity: .5; }
.part { fill: none; stroke-width: 8; opacity: .42; cursor: pointer; transition: opacity .3s, stroke-width .15s; }
.part.on { opacity: 1; }
.part:hover { stroke-width: 11; }
.disabled .part { cursor: default; stroke-width: 8; }
text { fill: var(--muted); font-size: 11px; text-anchor: middle; font-variant-numeric: tabular-nums; }
.value { fill: var(--text); font-size: 32px; font-weight: 600; }
.needle { transform-origin: 150px 150px; transition: rotate .4s ease-out; }
.needle line { stroke: var(--text); stroke-width: 3; stroke-linecap: round; }
.handle { outline: 0; cursor: grab; touch-action: none; }
.handle.held { cursor: grabbing; }
.disabled .handle { cursor: default; }
.reach { fill: transparent; }
.dot { fill: var(--text); stroke: var(--surface); stroke-width: 3; transition: r .12s; }
.handle:is(:hover, .held) .dot { r: 7.5px; }
.handle:focus-visible .dot { stroke: var(--focus); }
.handle:is(:hover, :focus-visible, .held) text { fill: var(--text); font-weight: 600; }
</style>
