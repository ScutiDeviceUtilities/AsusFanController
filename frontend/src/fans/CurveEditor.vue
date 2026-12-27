<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, ref } from 'vue'
import type { CurvePoint } from '../api/api'
import { useSize } from '../charts/usePan'
import { celsius, percent } from '../lib/units'
import { addPoint, movePoint, removePoint, sameCurve, speedAt } from './curve-points'

/** `save` comes when a drag ends, a moment after the last arrow key, and after adding or removing. */
const props = defineProps<{ points: CurvePoint[]; temp: number | null; disabled?: boolean }>()
const emit = defineEmits<{ save: [points: CurvePoint[]] }>()

const LEFT = 48, RIGHT = 20, TOP = 30, BOTTOM = 30
const KEYS_REST_MS = 500
const TICKS = [0, 20, 40, 60, 80, 100]

const box = ref<HTMLElement>()
const size = useSize(box)
const width = computed(() => Math.max(1, size.value.width - LEFT - RIGHT))
const height = computed(() => Math.max(1, size.value.height - TOP - BOTTOM))
const x = (temp: number) => LEFT + temp / 100 * width.value
const y = (speed: number) => TOP + (1 - speed / 100) * height.value

const moving = ref<CurvePoint[]>()
const shown = computed(() => moving.value ?? props.points)
const line = computed(() => shown.value.map(([temp, speed], index) => `${index ? 'L' : 'M'}${x(temp)} ${y(speed)}`).join(''))
/** Below the first and above the last point the speed stays the same. */
const ends = computed(() => {
  const first = shown.value[0], last = shown.value.at(-1)!
  return `M${x(0)} ${y(first[1])}L${x(first[0])} ${y(first[1])}M${x(last[0])} ${y(last[1])}L${x(100)} ${y(last[1])}`
})
const live = computed(() => props.temp === null ? undefined : { temp: props.temp, x: x(Math.min(100, props.temp)), y: y(speedAt(shown.value, props.temp)) })
const nameOf = ([temp, speed]: CurvePoint) => `${celsius(temp)}, ${percent(speed)}`

const active = ref<number>()
const drag = ref<{ index: number; from: { x: number; y: number }; start: CurvePoint[] }>()
let resting: ReturnType<typeof setTimeout> | undefined

/** Saves what is still on its way. Answers the points as they are now: the props follow only after the next render. */
function finish(): CurvePoint[] {
  clearTimeout(resting)
  const next = moving.value
  moving.value = undefined
  if (!next || sameCurve(next, props.points)) return props.points
  emit('save', next)
  return next
}
async function focusPoint(index: number) {
  await nextTick()
  box.value?.querySelectorAll<SVGGElement>('.point')[index]?.focus()
}
function remove(index: number) {
  const now = finish(), next = removePoint(now, index)
  if (next === now) return
  emit('save', next)
  void focusPoint(Math.min(index, next.length - 1))
}

function down(event: PointerEvent, index: number) {
  if (props.disabled) return
  if (event.button === 2) return remove(index)
  if (event.button) return
  const start = finish()
  ;(event.currentTarget as Element).setPointerCapture(event.pointerId)
  drag.value = { index, from: { x: event.clientX, y: event.clientY }, start }
}
function track(event: PointerEvent) {
  if (!drag.value) return
  const { index, from, start } = drag.value, [temp, speed] = start[index]
  moving.value = movePoint(start, index, temp + (event.clientX - from.x) / width.value * 100, speed - (event.clientY - from.y) / height.value * 100)
}
function up() {
  if (!drag.value) return
  drag.value = undefined
  finish()
}
function cancel() {
  drag.value = undefined
  moving.value = undefined
}

function add(event: MouseEvent) {
  if (props.disabled || (event.target as Element).closest('.point')) return
  const { left, top } = box.value!.getBoundingClientRect()
  const temp = (event.clientX - left - LEFT) / width.value * 100, speed = (1 - (event.clientY - top - TOP) / height.value) * 100
  if (temp < 0 || temp > 100) return
  const added = addPoint(finish(), temp, speed)
  if (!added) return
  emit('save', added.points)
  void focusPoint(added.index)
}

const STEPS: Record<string, [number, number]> = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, 1], ArrowDown: [0, -1] }
function key(event: KeyboardEvent, index: number) {
  if (props.disabled || drag.value) return
  const step = STEPS[event.key]
  if (step) {
    const [temp, speed] = shown.value[index], by = event.shiftKey ? 5 : 1
    moving.value = movePoint(shown.value, index, temp + step[0] * by, speed + step[1] * by)
    clearTimeout(resting)
    resting = setTimeout(finish, KEYS_REST_MS)
  } else if (event.key === 'Delete' || event.key === 'Backspace') remove(index)
  else return
  event.preventDefault()
}
function leave() {
  active.value = undefined
  if (!drag.value) finish()
}
onBeforeUnmount(finish)
</script>

<template>
  <div ref="box" class="time-chart curve" :class="{ disabled }" role="group" aria-label="Fan curve. Arrow keys move a point by 1, with Shift by 5. Delete removes it." @dblclick="add" @contextmenu.prevent>
    <svg :width="size.width" :height="size.height">
      <g aria-hidden="true">
        <g v-for="tick in TICKS" :key="tick">
          <line class="grid" :x1="LEFT" :x2="size.width - RIGHT" :y1="y(tick)" :y2="y(tick)" />
          <text :x="LEFT - 8" :y="y(tick) + 4" text-anchor="end">{{ percent(tick) }}</text>
          <text :x="x(tick)" :y="size.height - 8" text-anchor="middle">{{ celsius(tick) }}</text>
        </g>
        <path class="trace flat" :d="ends" />
        <path class="trace" :d="line" />
        <g v-if="live">
          <line class="now" :x1="live.x" :x2="live.x" :y1="TOP" :y2="size.height - BOTTOM" />
          <circle class="live" :cx="live.x" :cy="live.y" r="4" />
          <text class="now-text" :x="live.x" :y="TOP - 14" text-anchor="middle">Now {{ celsius(live.temp) }}</text>
        </g>
      </g>
      <g v-for="(point, index) in shown" :key="index" class="point" :class="{ held: drag?.index === index }" role="slider" :tabindex="disabled ? -1 : 0"
        :aria-label="`Point ${index + 1}`" aria-valuemin="0" aria-valuemax="100" :aria-valuenow="point[1]" :aria-valuetext="nameOf(point)" :aria-disabled="disabled || undefined"
        @pointerdown="down($event, index)" @pointermove="track" @pointerup="up" @pointercancel="cancel" @keydown="key($event, index)" @focus="active = index" @blur="leave">
        <circle class="reach" :cx="x(point[0])" :cy="y(point[1])" r="18" />
        <circle class="dot" :cx="x(point[0])" :cy="y(point[1])" r="7" />
        <text v-if="active === index || drag?.index === index" class="name" aria-hidden="true" :x="Math.min(size.width - 48, Math.max(LEFT + 36, x(point[0])))" :y="y(point[1]) + (point[1] > 88 ? 26 : -16)" text-anchor="middle">{{ nameOf(point) }}</text>
      </g>
    </svg>
  </div>
</template>

<style scoped>
.curve { height: 320px; user-select: none; }
.curve.disabled { opacity: .5; }
.trace { stroke: var(--chart-1); }
.flat { stroke-dasharray: 4 5; opacity: .75; }
.now { stroke: var(--edge); stroke-dasharray: 3 4; }
.live { fill: var(--chart-2); }
.time-chart .now-text { fill: var(--text); }
.point { cursor: grab; outline: 0; touch-action: none; }
.point.held { cursor: grabbing; }
.disabled .point { cursor: default; }
.reach { fill: transparent; }
.dot { fill: var(--chart-1); stroke: var(--surface); stroke-width: 2; }
.point:hover .dot { stroke: var(--text); }
.point:focus-visible .dot { stroke: var(--focus); stroke-width: 3; }
.time-chart .name { fill: var(--text); font-weight: 600; paint-order: stroke; stroke: var(--surface); stroke-width: 4; }
</style>
