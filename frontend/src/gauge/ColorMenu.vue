<script setup lang="ts">
import { nextTick, ref } from 'vue'
import MenuPopover from '../ui/MenuPopover.vue'

/** The settings of one colour. Without `temp` its temperature is fixed. */
const props = defineProps<{ color: string; temp?: number; tempLabel: string; least: boolean; anchor?: HTMLElement; disabled?: boolean }>()
const emit = defineEmits<{ color: [color: string]; temp: [temp: number]; remove: [] }>()
const menu = ref<InstanceType<typeof MenuPopover>>()

async function setTemp(event: Event) {
  const input = event.target as HTMLInputElement
  emit('temp', input.valueAsNumber)
  await nextTick()
  // The value may have been limited, and Vue sees no change then.
  input.value = String(props.temp)
}
function remove() {
  menu.value?.close()
  emit('remove')
}
defineExpose({ open: () => menu.value?.open(props.anchor) })
</script>

<template>
  <MenuPopover ref="menu" :anchor="anchor">
    <!-- The arrow keys belong to the number field here, not to the menu. -->
    <div class="settings" @keydown.stop>
      <label class="line"><span>Colour</span><input type="color" :value="color" :disabled="disabled" @change="emit('color', ($event.target as HTMLInputElement).value)"></label>
      <label v-if="temp !== undefined" class="line"><span>{{ tempLabel }}</span><span class="input-group"><input type="number" min="0" max="100" step="1" inputmode="numeric" :value="temp" :disabled="disabled" @change="setTemp"><span>°C</span></span></label>
      <button class="secondary error" type="button" :disabled="disabled || least" @click="remove">Remove colour</button>
    </div>
  </MenuPopover>
</template>

<style scoped>
.settings { display: grid; gap: 8px; min-width: 220px; padding: 8px; }
.line { display: flex; align-items: center; justify-content: space-between; gap: 16px; font-weight: 600; }
.input-group { width: 104px; font-weight: 400; }
input[type=color] { width: 104px; height: 36px; padding: 0; border: 0; background: none; cursor: pointer; }
input[type=color]::-webkit-color-swatch-wrapper { padding: 0; }
input[type=color]::-webkit-color-swatch { border: 1px solid var(--edge); border-radius: var(--radius); }
@media (max-width: 767px) { input[type=color] { height: 44px; } }
</style>
