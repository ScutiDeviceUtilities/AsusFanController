<script setup lang="ts">
import { ref } from 'vue'
import type { LightRange } from '../api/api'
import { HIGHEST, shownColor } from '../keyboard/light-ranges'
import { celsius } from '../lib/units'
import { colorName, gradientOf } from './gauge-colors'

/** The blended colours from 0 to 100 °C with a handle for each. `move` comes on every step of a drag, `done` when it ends. */
const props = defineProps<{ colors: LightRange[]; disabled?: boolean }>()
const emit = defineEmits<{ move: [index: number, temp: number]; done: []; cancel: []; nudge: [index: number, temp: number] }>()
const box = ref<HTMLElement>()
const drag = ref<{ index: number; x: number; temp: number }>()

function down(event: PointerEvent, index: number) {
  if (props.disabled || event.button) return
  ;(event.currentTarget as Element).setPointerCapture(event.pointerId)
  drag.value = { index, x: event.clientX, temp: props.colors[index][0] }
}
function track(event: PointerEvent) {
  if (drag.value) emit('move', drag.value.index, drag.value.temp + (event.clientX - drag.value.x) / box.value!.clientWidth * HIGHEST)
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
const STEPS: Record<string, number> = { ArrowLeft: -1, ArrowDown: -1, ArrowRight: 1, ArrowUp: 1, PageDown: -10, PageUp: 10 }
function key(event: KeyboardEvent, index: number) {
  const step = STEPS[event.key]
  if (!step || props.disabled || drag.value) return
  event.preventDefault()
  emit('nudge', index, props.colors[index][0] + step * (event.shiftKey ? 5 : 1))
}
</script>

<template>
  <div ref="box" class="editor" :class="{ disabled }" role="group" aria-label="Gauge colours. The arrow keys move a colour by 1 degree, with Shift by 5.">
    <div class="bar" :style="{ background: gradientOf(colors) }" />
    <span v-for="([temp, color], index) in colors" :key="index" class="grip" :class="{ held: drag?.index === index }" :style="{ left: `${temp}%`, '--color': shownColor(color) }" role="slider" :tabindex="disabled ? -1 : 0"
      :aria-label="`${colorName(color)}, colour ${index + 1}`" :aria-valuemin="index ? colors[index - 1][0] + 1 : 0" :aria-valuemax="colors[index + 1] ? colors[index + 1][0] - 1 : HIGHEST" :aria-valuenow="temp" :aria-valuetext="celsius(temp)" :aria-disabled="disabled || undefined"
      @pointerdown="down($event, index)" @pointermove="track" @pointerup="up" @pointercancel="cancel" @keydown="key($event, index)" @blur="drag || emit('done')"><span aria-hidden="true">{{ temp }}°</span></span>
  </div>
</template>

<style scoped>
.editor { position: relative; height: 58px; margin-inline: 14px; user-select: none; }
.disabled { opacity: .5; }
.bar { position: absolute; inset: 37px -4px auto; height: 6px; border-radius: 999px; }
.grip { position: absolute; inset-block-start: 29px; width: 22px; height: 22px; translate: -50%; border: 3px solid var(--text); border-radius: 50%; background: var(--color); box-shadow: 0 0 0 3px var(--surface); cursor: grab; touch-action: none; }
.grip::before { content: ""; position: absolute; inset: -12px; border-radius: 50%; }
.grip.held { cursor: grabbing; }
.disabled .grip { cursor: default; }
.grip:is(:hover, :focus-visible, .held) { z-index: 1; }
.grip > span { position: absolute; inset-block-end: calc(100% + 6px); inset-inline-start: 50%; translate: -50%; padding: 1px 7px; border-radius: var(--radius); background: var(--text); color: var(--surface); font-size: 12px; font-weight: 600; font-variant-numeric: tabular-nums; opacity: 0; pointer-events: none; transition: opacity .12s; }
.grip:is(:hover, :focus-visible, .held) > span { opacity: 1; }
.disabled .grip > span { display: none; }
</style>
