<script setup lang="ts">
import { computed, ref, useId, watch } from 'vue'
import { useApi } from '../api/api'
import type { Preset } from '../api/api'
import { errorText } from '../lib/format'
import AppDialog from '../ui/AppDialog.vue'
import { press } from '../ui/usePress'
import { speedsText } from './preset-text'

const props = defineProps<{ speeds: number[]; presets: Preset[] }>()
const open = defineModel<boolean>('open', { required: true })
const api = useApi()
const id = useId()
const name = ref('')
const error = ref('')
/** The speeds of the moment the dialog opened. */
const chosen = ref<number[]>([])
const button = ref<HTMLButtonElement>()
const replaces = computed(() => props.presets.some((preset) => !preset.builtin && preset.name === name.value.trim()))
watch(open, (now) => { if (now) { name.value = ''; error.value = ''; chosen.value = [...props.speeds] } })

async function save() {
  error.value = name.value.trim() ? '' : 'Enter a name.'
  if (error.value) return
  const result = await press(button.value!, () => api.savePreset(name.value.trim(), chosen.value), { lazy: true, loading: 'Saving', done: 'Saved' })
  if (!result) return
  if (result.ok) open.value = false
  else error.value = errorText(result.error)
}
</script>

<template>
  <AppDialog v-model:open="open" title="Save as preset">
    <form novalidate @submit.prevent="save">
      <p class="muted">{{ speedsText(chosen) }}</p>
      <div class="field">
        <label :for="id">Name</label>
        <input :id="id" v-model="name" autofocus autocomplete="off" maxlength="40" :aria-invalid="!!error" :aria-describedby="`${id}-hint ${id}-error`">
        <p :id="`${id}-hint`" class="hint">{{ replaces ? 'Replaces your preset with this name.' : 'You find it under Presets and in the tray menu.' }}</p>
        <p :id="`${id}-error`" class="field-error" role="alert">{{ error }}</p>
      </div>
      <div class="dialog-actions">
        <button class="secondary" type="button" data-close @click="open = false">Cancel</button>
        <button ref="button" class="primary" type="submit" :data-widest="'Saving...\nFailed'">Save</button>
      </div>
    </form>
  </AppDialog>
</template>
