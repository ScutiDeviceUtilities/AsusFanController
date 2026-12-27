<script setup lang="ts">
import { ref, useId } from 'vue'
import type { LightRange } from '../api/api'
import { LEAST, paint, sameRanges, shownColor } from '../keyboard/light-ranges'
import { celsius } from '../lib/units'
import ColorMenu from './ColorMenu.vue'
import { colorName, moveColor, removeColor } from './gauge-colors'

/** One colour of the gauges. A press opens its settings. */
const props = defineProps<{ colors: LightRange[]; index: number; disabled?: boolean }>()
const emit = defineEmits<{ save: [colors: LightRange[]] }>()
const id = useId()
const button = ref<HTMLButtonElement>()
const open = ref(false)

function setTemp(temp: number) {
  const next = moveColor(props.colors, props.index, temp)
  if (!sameRanges(next, props.colors)) emit('save', next)
}
</script>

<template>
  <li>
    <button ref="button" class="cell" type="button" :popovertarget="id" :aria-expanded="open" :disabled="disabled" title="Change this colour">
      <i :style="{ background: shownColor(colors[index][1]) }" /><span>{{ colorName(colors[index][1]) }}</span><strong>{{ celsius(colors[index][0]) }}</strong>
    </button>
    <ColorMenu :id="id" :anchor="button" :aria-label="`${colorName(colors[index][1])} at ${celsius(colors[index][0])}`" :color="colors[index][1]" :temp="colors[index][0]" temp-label="Pure at" :least="colors.length <= LEAST" :disabled="disabled"
      @toggle="open = $event" @color="emit('save', paint(colors, index, $event))" @temp="setTemp" @remove="emit('save', removeColor(colors, index))" />
  </li>
</template>

<style scoped>
.cell { display: grid; grid-template-columns: 10px minmax(0, 1fr); align-items: center; gap: 0 8px; width: 100%; padding: 10px 12px; background: var(--panel); font-variant-numeric: tabular-nums; text-align: start; }
.cell[aria-expanded=true] { background: var(--hover); }
i { width: 10px; height: 10px; border-radius: 50%; }
span { color: var(--muted); font-size: 12px; }
strong { grid-column: 2; }
</style>
