<script setup lang="ts">
import { computed, onBeforeUnmount, ref, useId, watch } from 'vue'
import type { Reading } from '../api/api'
import { nearest, runsOf, tickStep, timeLimits, timeTicks } from '../charts/chart-window'
import type { Point } from '../charts/chart-window'
import { usePan, useSize } from '../charts/usePan'
import { celsius, rpm } from '../lib/units'
import { curveOf, scaleOf, SPANS, spotsOf } from './history-view'
import type { Spot } from './history-view'

/** `index` is the place of the line in a Spot. A fan is read on the right scale. */
export interface HistoryLine { index: number; name: string; color: string; fan: boolean }

const props = defineProps<{ readings: Reading[]; lines: HistoryLine[]; interval: number }>()
/** The place in SPANS. */
const level = defineModel<number>('level', { required: true })
/** The end of the view in Unix seconds; `null` follows the newest reading. */
const held = defineModel<number | null>('held', { required: true })
const emit = defineEmits<{ spot: [spot: Spot | null]; step: [seconds: number] }>()

const LEFT = 48, RIGHT = 70, TOP = 10, BOTTOM = 26, PARTS = 4
const clip = useId()
const box = ref<HTMLElement>()
const size = useSize(box)
const plot = computed(() => Math.max(1, size.value.width - LEFT - RIGHT))
const now = ref(Date.now() / 1000)
watch(() => props.readings, () => { now.value = Date.now() / 1000 })

const span = ref(SPANS[level.value])
const limits = computed(() => timeLimits(props.readings[0]?.at, now.value, span.value))
const { end, drag, canMove, live, down, track, up, wheel, key } = usePan(() => limits.value, () => span.value, () => span.value / plot.value, held)
const start = computed(() => end.value - span.value)
const x = (at: number) => LEFT + (at - start.value) / span.value * plot.value

// ---- zoom ----
/** The part of the view that stays in place, from 0 at the left to 1 at the right. */
let anchor = 1
let frame = 0
const ZOOM_MS = 240
watch(level, (next) => {
  const from = span.value, to = SPANS[next], share = held.value === null ? 1 : anchor
  const fixed = start.value + share * from, wasLive = held.value === null, began = performance.now()
  anchor = 1
  cancelAnimationFrame(frame)
  const step = (at: number) => {
    const done = Math.min(1, Math.max(0, (at - began) / ZOOM_MS))
    span.value = from * (to / from) ** (1 - (1 - done) ** 3)
    if (!wasLive) {
      const wanted = fixed + (1 - share) * span.value
      held.value = wanted >= limits.value.last ? null : Math.max(limits.value.first, wanted)
    }
    if (done < 1) frame = requestAnimationFrame(step)
  }
  frame = requestAnimationFrame(step)
})
onBeforeUnmount(() => cancelAnimationFrame(frame))
const zoom = (by: number) => { level.value = Math.min(SPANS.length - 1, Math.max(0, level.value + by)) }

let wheeled = -Infinity
function onWheel(event: WheelEvent) {
  if (!event.ctrlKey) return wheel(event)
  event.preventDefault()
  // A touchpad sends many small steps for one pinch.
  if (!event.deltaY || event.timeStamp - wheeled < 120) return
  wheeled = event.timeStamp
  anchor = Math.min(1, Math.max(0, (inBox(event) - LEFT) / plot.value))
  zoom(Math.sign(event.deltaY))
}
function onKey(event: KeyboardEvent) {
  const by = { '+': -1, '=': -1, '-': 1 }[event.key]
  if (by === undefined || event.ctrlKey) return key(event)
  event.preventDefault()
  zoom(by)
}

// ---- lines ----
const width = computed(() => Math.max(2, span.value / plot.value * 7))
const spots = computed(() => spotsOf(props.readings, start.value, end.value, width.value))
const scale = (fan: boolean, steps: number[]) => scaleOf(props.lines.filter((line) => line.fan === fan).flatMap(({ index }) => spots.value.flatMap(({ values }) => values[index] ?? [])), steps, PARTS)
const heat = computed(() => scale(false, [5, 10, 15, 20, 25, 50]))
const speed = computed(() => scale(true, [250, 500, 1000, 2000, 5000]))
/** 0 at the bottom line, 1 at the top line. */
const height = (share: number) => TOP + (1 - share) * (size.value.height - TOP - BOTTOM)
const y = (value: number, fan: boolean) => {
  const { from, step } = fan ? speed.value : heat.value
  return height((value - from) / (PARTS * step))
}
const grid = computed(() => Array.from({ length: PARTS + 1 }, (_, index) => {
  const fan = speed.value.from + index * speed.value.step
  return { at: height(index / PARTS), heat: celsius(heat.value.from + index * heat.value.step), speed: index === PARTS ? rpm(fan) : fan.toLocaleString() }
}))
const drawn = computed(() => props.lines.map((line) => {
  const points = spots.value.flatMap(({ at, values }): Point[] => values[line.index] == null ? [] : [[at, values[line.index]!]])
  return { ...line, path: runsOf(points, 2.5 * Math.max(props.interval, width.value)).map((run) => curveOf(run.map(([at, value]) => [x(at), y(value, line.fan)]))).join('') }
}))

// ---- time ----
const most = computed(() => Math.max(3, plot.value / 58))
const step = computed(() => tickStep(SPANS[level.value], most.value))
watch(step, (seconds) => emit('step', seconds), { immediate: true })
const ticks = computed(() => timeTicks(start.value, end.value, most.value).filter((at) => x(at) > LEFT + 14 && x(at) < LEFT + plot.value - 6))
const clock = (at: number, exact: boolean) => new Date(at * 1000).toLocaleTimeString(undefined, { hour: 'numeric', minute: '2-digit', second: exact ? '2-digit' : undefined })

// ---- pointer ----
const pointer = ref<number | null>(null)
const inBox = (event: MouseEvent) => event.clientX - box.value!.getBoundingClientRect().left
const spot = computed(() => {
  if (pointer.value === null || drag.value) return null
  const wanted = start.value + (pointer.value - LEFT) / plot.value * span.value
  const inView = spots.value.filter(({ at }) => at >= start.value && at <= end.value)
  const at = nearest(inView.map((one): Point => [one.at, 0]), wanted)?.[0]
  if (at === undefined || Math.abs(at - wanted) > Math.max(2.5 * props.interval, width.value, span.value / 60)) return null
  return inView.find((one) => one.at === at)!
})
watch(spot, (found) => emit('spot', found))
function move(event: PointerEvent) { if (!track(event)) pointer.value = inBox(event) }
</script>

<template>
  <div ref="box" class="time-chart" :class="{ movable: canMove, dragging: drag }" tabindex="0" role="group"
    :aria-label="`Graph of temperature and fan speed. Plus and minus zoom.${canMove ? ' The left and right arrow keys move through time, End returns to now.' : ''}`"
    @pointerdown="down" @pointermove="move" @pointerup="up" @pointercancel="up" @pointerleave="pointer = null" @dblclick="live" @wheel="onWheel" @keydown.self="onKey">
    <svg :width="size.width" :height="size.height" aria-hidden="true">
      <clipPath :id="clip"><rect :x="LEFT" y="0" :width="plot" :height="size.height" /></clipPath>
      <g v-for="(line, index) in grid" :key="index">
        <line class="grid" :class="{ base: !index }" :x1="LEFT" :x2="LEFT + plot" :y1="line.at" :y2="line.at" />
        <text :x="LEFT - 10" :y="line.at + 4" text-anchor="end">{{ line.heat }}</text>
        <text :x="LEFT + plot + 10" :y="line.at + 4">{{ line.speed }}</text>
      </g>
      <g v-for="tick in ticks" :key="tick">
        <line class="base" :x1="x(tick)" :x2="x(tick)" :y1="size.height - BOTTOM" :y2="size.height - BOTTOM + 5" />
        <text v-if="!spot || Math.abs(x(spot.at) - x(tick)) > 68" :x="x(tick)" :y="size.height - 6" text-anchor="middle">{{ clock(tick, step < 60).replace(/\s?[AP]M$/i, '') }}</text>
      </g>
      <line v-if="spot" class="cross" :x1="x(spot.at)" :x2="x(spot.at)" :y1="TOP" :y2="size.height - BOTTOM" />
      <g :clip-path="`url(#${clip})`"><path v-for="line in drawn" :key="line.index" class="trace" :style="{ stroke: line.color }" :d="line.path" /></g>
      <template v-if="spot">
        <template v-for="line in lines" :key="line.index"><circle v-if="spot.values[line.index] != null" class="mark" :cx="x(spot.at)" :cy="y(spot.values[line.index]!, line.fan)" r="5" :style="{ fill: line.color }" /></template>
      </template>
    </svg>
    <span v-if="spot" class="when small" :style="{ left: `${Math.min(LEFT + plot - 40, Math.max(LEFT + 40, x(spot.at)))}px` }">{{ clock(spot.at, true) }}</span>
  </div>
</template>

<style scoped>
.time-chart { outline-offset: 2px; }
.movable { cursor: grab; }
.dragging { cursor: grabbing; user-select: none; }
.base { stroke: var(--edge); }
.when { position: absolute; bottom: 0; padding: 2px 8px; border-radius: var(--radius); background: var(--float); transform: translateX(-50%); pointer-events: none; white-space: nowrap; font-variant-numeric: tabular-nums; }
</style>
