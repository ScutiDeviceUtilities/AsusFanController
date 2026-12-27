<script setup lang="ts">
import { ref, useId } from 'vue'
import type { LightRange } from '../api/api'
import ColorMenu from '../gauge/ColorMenu.vue'
import { LEAST, moveStart, paint, rangeName, removeRange, sameRanges, shownColor } from './light-ranges'

/** One colour. A press opens its settings. */
const props = defineProps<{ ranges: LightRange[]; index: number; current: boolean; disabled?: boolean }>()
const emit = defineEmits<{ save: [ranges: LightRange[]] }>()
const id = useId()
const button = ref<HTMLButtonElement>()
const menu = ref<InstanceType<typeof ColorMenu>>()
const open = ref(false)

function setStart(temp: number) {
  const next = moveStart(props.ranges, props.index, temp)
  if (!sameRanges(next, props.ranges)) emit('save', next)
}
defineExpose({ open: () => menu.value?.open() })
</script>

<template>
  <li>
    <button ref="button" class="row" :class="{ current }" type="button" :popovertarget="id" :aria-expanded="open" :disabled="disabled" title="Change this colour">
      <span class="dot" :style="{ background: shownColor(ranges[index][1]) }" />{{ rangeName(ranges, index) }}
    </button>
    <ColorMenu :id="id" ref="menu" :anchor="button" :aria-label="rangeName(ranges, index)" :color="ranges[index][1]" :temp="index ? ranges[index][0] : undefined" temp-label="Starts at" :least="ranges.length <= LEAST" :disabled="disabled"
      @toggle="open = $event" @color="emit('save', paint(ranges, index, $event))" @temp="setStart" @remove="emit('save', removeRange(ranges, index))" />
  </li>
</template>

<style scoped>
.row { display: flex; align-items: center; gap: 10px; width: 100%; min-height: 34px; color: var(--muted); font-variant-numeric: tabular-nums; text-align: start; white-space: nowrap; }
.row.current { color: var(--text); font-weight: 600; }
.row[aria-expanded=true] { background: var(--hover); }
.dot { width: 12px; height: 12px; flex: none; border-radius: 50%; }
@media (max-width: 767px) { .row { min-height: 44px; } }
</style>
