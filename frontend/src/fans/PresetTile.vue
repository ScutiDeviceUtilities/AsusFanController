<script setup lang="ts">
import { ref } from 'vue'
import { useApi } from '../api/api'
import type { Preset } from '../api/api'
import { errorText } from '../lib/format'
import Icon from '../ui/Icon.vue'
import { toast } from '../ui/toast'
import { press } from '../ui/usePress'
import { speedsText } from './preset-text'

const props = defineProps<{ preset: Preset; active: boolean; disabled?: boolean }>()
const emit = defineEmits<{ remove: [] }>()
const api = useApi()
const status = ref<HTMLElement>()

async function apply(event: Event) {
  const result = await press(event.currentTarget as HTMLElement, () => api.applyPreset(props.preset.name), { label: status.value, loading: 'Applying', done: 'Applied', lazy: true })
  if (result && !result.ok) toast(errorText(result.error), 'error')
}
</script>

<template>
  <div class="tile" :class="{ active, disabled }">
    <Icon name="fan" />
    <span class="tile-text">
      <button class="row-open" type="button" :disabled="disabled" :aria-pressed="active" :title="`Use ${preset.name}`" @click="apply">{{ preset.name }}</button>
      <span class="muted small">{{ speedsText(preset.speeds) }}</span>
    </span>
    <span v-show="active" class="badge positive">In use</span>
    <span ref="status" class="muted small status" aria-hidden="true" />
    <button v-if="!preset.builtin" class="icon-button" type="button" :disabled="disabled" :aria-label="`Delete ${preset.name}`" title="Delete" @click="emit('remove')"><Icon name="trash" /></button>
  </div>
</template>

<style scoped>
.tile { background: var(--surface); }
.tile.active { background: var(--accent-soft); }
.tile.disabled { pointer-events: none; }
.tile > .icon { color: var(--muted); }
.tile.active > .icon { color: var(--accent); }
</style>
