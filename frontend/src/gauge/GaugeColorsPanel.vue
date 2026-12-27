<script setup lang="ts">
import { useLighting } from '../keyboard/useLighting'
import ColorCount from './ColorCount.vue'
import { addColor, DEFAULT_GAUGE, dropColor, moveColor } from './gauge-colors'
import GaugeColorBar from './GaugeColorBar.vue'
import GaugeColorCell from './GaugeColorCell.vue'
import { useMoving } from './useMoving'

defineProps<{ disabled?: boolean }>()
const { light, error, save: send } = useLighting()
const { shown, move, cancel, finish, nudge, save } = useMoving(() => light.value?.gauge ?? DEFAULT_GAUGE, moveColor, (gauge) => { void send({ gauge }) })
</script>

<template>
  <section class="panel">
    <div class="head">
      <h3>Gauge colours</h3>
      <ColorCount :count="shown.length" :disabled="disabled" @less="save(dropColor(shown))" @more="save(addColor(shown))" />
    </div>
    <GaugeColorBar :colors="shown" :disabled="disabled" @move="move" @done="finish" @cancel="cancel" @nudge="nudge" />
    <ul><GaugeColorCell v-for="(_, index) in shown" :key="index" :colors="shown" :index="index" :disabled="disabled" @save="save" /></ul>
    <p class="hint">Drag a handle to set where a colour is pure. Between two colours they blend. Press a colour to change it. Changes are saved at once.</p>
    <p v-if="error" class="error" role="alert">The change was not saved. {{ error }}</p>
  </section>
</template>

<style scoped>
ul { display: grid; grid-template-columns: repeat(auto-fit, minmax(110px, 1fr)); gap: 8px; margin: 0; padding: 0; list-style: none; }
</style>
