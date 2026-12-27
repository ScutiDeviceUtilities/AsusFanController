<script setup lang="ts">
import { computed, ref } from 'vue'
import type { LightRange } from '../api/api'
import ColorCount from '../gauge/ColorCount.vue'
import { useMoving } from '../gauge/useMoving'
import LightGauge from './LightGauge.vue'
import LightRangeRow from './LightRangeRow.vue'
import { addRange, dropRange, moveStart } from './light-ranges'

const props = defineProps<{ ranges: LightRange[]; temp: number | null; chip: string; disabled?: boolean }>()
const emit = defineEmits<{ save: [ranges: LightRange[]] }>()

const rows = ref<InstanceType<typeof LightRangeRow>[]>()
const { shown, move, cancel, finish, nudge, save } = useMoving(() => props.ranges, moveStart, (ranges) => emit('save', ranges))
const current = computed(() => props.temp === null ? -1 : shown.value.findLastIndex(([start]) => start <= Math.max(0, props.temp!)))
</script>

<template>
  <section class="panel colors-panel">
    <div class="head">
      <h3>My own colours</h3>
      <ColorCount :count="shown.length" :disabled="disabled" @less="save(dropRange(shown))" @more="save(addRange(shown))" />
    </div>
    <div class="colors">
      <LightGauge class="dial" :ranges="shown" :current="current" :temp="temp" :chip="chip" :disabled="disabled" @move="move" @done="finish" @cancel="cancel" @nudge="nudge" @pick="rows?.[$event]?.open()" />
      <ul>
        <LightRangeRow v-for="(_, index) in shown" :key="index" ref="rows" :ranges="shown" :index="index" :current="index === current" :disabled="disabled" @save="save" />
      </ul>
    </div>
    <p class="hint">Drag a handle to move where a colour starts. Press a colour to change or remove it. A colour stays until the chip is 2 °C below its range, so it does not flicker.</p>
  </section>
</template>

<style scoped>
.colors-panel { grid-template-rows: auto 1fr auto; align-content: stretch; }
.colors { display: flex; align-items: center; justify-content: space-evenly; flex-wrap: wrap; gap: 24px; padding-block: 16px 8px; }
.dial { flex: 0 1 420px; min-width: min(100%, 260px); }
ul { display: grid; gap: 2px; min-width: 170px; margin: 0; padding: 0; list-style: none; }
.hint { margin: 0; }
</style>
