<script setup lang="ts">
import { computed, useId } from 'vue'
import EngineNotice from '../fans/EngineNotice.vue'
import { useEngine } from '../fans/useEngine'
import ColorChoice from '../keyboard/ColorChoice.vue'
import { leaders } from '../keyboard/light-ranges'
import LightRangePanel from '../keyboard/LightRangePanel.vue'
import { useLighting } from '../keyboard/useLighting'
import AlertBox from '../ui/AlertBox.vue'
import RangeSlider from '../ui/RangeSlider.vue'

const id = useId()
const { last, loading, usable } = useEngine()
const { light, brightness, error, save } = useLighting()
const chips = computed(() => leaders(light.value?.source ?? 'cpu', last.value?.temp ?? null, last.value?.gpuTemp ?? null))
const isOn = (event: Event) => (event.target as HTMLInputElement).checked
</script>

<template>
  <div class="page">
    <h2 class="sr-only">Keyboard</h2>
    <EngineNotice />
    <template v-if="light">
      <AlertBox v-if="light.enabled && light.error" tone="warning" title="The keyboard did not take the colour">The app tries again every 30 seconds. The fans are not affected. {{ light.error }}</AlertBox>
      <p v-if="error" class="error" role="alert">The change was not saved. {{ error }}</p>
      <div class="columns">
        <section class="panel">
          <h3>Keyboard light</h3>
          <label class="switch"><span>Colour by temperature<span class="hint">Goes through Armoury Crate, which must be installed. It works while this app is in the tray. When you turn it off or quit the app, Armoury Crate gets the keyboard back.</span></span><input type="checkbox" role="switch" :checked="light.enabled" :disabled="!usable" @change="save({ enabled: isOn($event) })"></label>
          <label class="switch"><span>Smooth colour changes<span class="hint">Fades to the next colour in one second. Off: changes at once.</span></span><input type="checkbox" role="switch" :checked="light.transition" :disabled="!usable" @change="save({ transition: isOn($event) })"></label>
          <div class="field">
            <label :for="`${id}-brightness`">Brightness</label>
            <div class="brightness">
              <RangeSlider :id="`${id}-brightness`" v-model="brightness" :step="5" :disabled="!usable" :aria-valuetext="`${brightness} %`" />
              <output class="number" :for="`${id}-brightness`">{{ brightness }} %</output>
            </div>
          </div>
          <p v-if="light.source === 'auto'" class="hint">The left half follows the CPU, the right half the GPU. While the GPU is off, or on a keyboard with one light, the whole keyboard follows the CPU. The GPU temperature needs an NVIDIA GPU.</p>
          <p v-else-if="light.source === 'gpu'" class="hint">While the GPU is off, it counts as cold. Its temperature needs an NVIDIA GPU.</p>
        </section>
        <div class="side">
          <ColorChoice :light="light" :chips="chips" :disabled="!usable" @save="save" />
          <LightRangePanel v-if="light.own" :ranges="light.ranges" :temp="chips[0].temp" :chip="chips[0].chip" :disabled="!usable" @save="save({ ranges: $event })" />
        </div>
      </div>
    </template>
    <template v-else-if="loading"><div class="skeleton short" aria-hidden="true" /><div class="skeleton room" aria-hidden="true" /></template>
    <p class="sr-only" role="status">{{ loading ? 'Loading keyboard settings…' : '' }}</p>
  </div>
</template>

<style scoped>
.columns { display: grid; grid-template-columns: minmax(0, 1fr); align-items: start; gap: var(--gap); }
@media (min-width: 1100px) { .columns { grid-template-columns: minmax(280px, 2fr) minmax(0, 5fr); } }
.side { display: grid; grid-template-columns: minmax(0, 1fr); align-content: start; gap: var(--gap); }
.short { min-height: 130px; }
.room { min-height: 320px; }
.brightness { display: grid; grid-template-columns: minmax(0, 1fr) 6ch; align-items: center; gap: 16px; }
.brightness > output { text-align: end; }
</style>
