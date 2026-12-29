<script setup lang="ts">
import { reactive, ref, useId, watch } from 'vue'
import { useApi } from '../api/api'
import EngineNotice from '../fans/EngineNotice.vue'
import FanRangeField from '../fans/FanRangeField.vue'
import { useEngine } from '../fans/useEngine'
import GaugeColorsPanel from '../gauge/GaugeColorsPanel.vue'
import { change, useData } from '../lib/data'
import { errorText } from '../lib/format'
import UpdateField from '../shell/UpdateField.vue'
import { focusError } from '../ui/focus-error'
import RangeSlider from '../ui/RangeSlider.vue'
import RetryButton from '../ui/RetryButton.vue'
import SelectMenu from '../ui/SelectMenu.vue'
import { theme } from '../ui/theme'
import type { Theme } from '../ui/theme'
import { press } from '../ui/usePress'

const THEMES = [{ value: 'system', label: 'System' }, { value: 'light', label: 'Light' }, { value: 'dark', label: 'Dark' }]
const seconds = (ms: number) => `${ms / 1000} s`

const api = useApi()
const id = useId()
const { data, error, restart } = useData('settings')
const { last, usable } = useEngine()
const page = ref<HTMLFormElement>()
const button = ref<HTMLButtonElement>()
const errors = reactive({ rpm: '', server: '' })
const form = reactive({ autostart: false, pollMs: 2000, minRpm: 3000, maxRpm: 6300 })
const saved = { ...form }
type Form = typeof form
/** New data never replaces what the user is changing. */
function take(next: Partial<Form>) {
  for (const name of Object.keys(next) as (keyof Form)[]) {
    if (form[name] === saved[name]) Object.assign(form, { [name]: next[name] })
    Object.assign(saved, { [name]: next[name] })
  }
}
watch(data, (now) => { if (now) take({ autostart: now.autostart }) }, { immediate: true })
watch(last, (now) => { if (now) take({ pollMs: now.pollMs, minRpm: now.minRpm, maxRpm: now.maxRpm }) }, { immediate: true })

/** An unsaved range would hide the detected one. */
function showSavedRange() {
  Object.assign(form, { minRpm: saved.minRpm, maxRpm: saved.maxRpm })
  errors.rpm = ''
}
function rangeError(lowest: number, highest: number) {
  if (!Number.isInteger(highest) || highest < 1000 || highest > 20_000) return 'Enter a whole number from 1,000 to 20,000 as the highest speed.'
  if (!Number.isInteger(lowest) || lowest < 0 || lowest > highest - 500) return 'Enter a whole number as the lowest speed, at least 500 below the highest.'
  return ''
}

async function save() {
  const { autostart, pollMs, minRpm, maxRpm } = form
  errors.server = ''
  const rangeChanged = minRpm !== saved.minRpm || maxRpm !== saved.maxRpm
  errors.rpm = rangeChanged ? rangeError(minRpm, maxRpm) : ''
  if (errors.rpm) return focusError(page.value)
  const result = await press(button.value!, async () => {
    if (autostart !== saved.autostart) await change(api, 'settings', () => ({ autostart }), () => api.saveSettings({ autostart }))
    if (pollMs !== saved.pollMs) { await api.setPoll(pollMs); saved.pollMs = pollMs }
    if (rangeChanged) { await api.setRpmRange(minRpm, maxRpm); Object.assign(saved, { minRpm, maxRpm }) }
  }, { lazy: true, loading: 'Saving', done: 'Saved' })
  if (result && !result.ok) errors.server = errorText(result.error)
}
</script>

<template>
  <div class="page">
    <h2 class="sr-only">Settings</h2>
    <EngineNotice />
    <p v-if="error" class="error" role="alert">{{ data ? 'Refresh failed, showing older settings.' : '' }} {{ error }} <RetryButton :retry="restart" /></p>
    <GaugeColorsPanel v-if="last" :disabled="!usable" />
    <form v-if="data || !error" ref="page" class="page-form" :class="{ 'loading-form': !data }" :inert="!data" novalidate @submit.prevent="save">
      <div class="grid wide">
        <section class="panel">
          <h3>App</h3>
          <label class="switch"><span>Start with Windows<span class="hint">Starts in the tray, without a window. The fan engine always starts with Windows.</span></span><input v-model="form.autostart" type="checkbox" role="switch"></label>
          <div class="field">
            <span class="label">Theme</span>
            <SelectMenu :value="theme" label="Theme" :options="THEMES" @update:value="theme = $event as Theme" />
            <p class="hint">Changes at once. System follows Windows.</p>
          </div>
          <UpdateField />
        </section>
        <section class="panel">
          <h3>Fan engine</h3>
          <div class="field">
            <label :for="`${id}-poll`">Read the sensors every</label>
            <div class="poll">
              <RangeSlider :id="`${id}-poll`" v-model="form.pollMs" :min="500" :max="10000" :step="500" :disabled="!usable" :aria-valuetext="seconds(form.pollMs)" :aria-describedby="`${id}-poll-hint`" />
              <output class="number" :for="`${id}-poll`">{{ seconds(form.pollMs) }}</output>
            </div>
            <p :id="`${id}-poll-hint`" class="hint">A shorter time reacts faster to heat and uses a little more power.</p>
          </div>
          <FanRangeField v-model:lowest="form.minRpm" v-model:highest="form.maxRpm" :detecting="last?.detecting ?? null" :disabled="!usable" :error="errors.rpm" @detect="showSavedRange" />
        </section>
      </div>
      <div class="page-foot">
        <p class="field-error" role="alert">{{ errors.server }}</p>
        <button ref="button" class="primary" type="submit" :data-widest="'Saving...\nFailed'">Save</button>
      </div>
    </form>
    <p class="sr-only" role="status">{{ data || error ? '' : 'Loading settings…' }}</p>
  </div>
</template>

<style scoped>
.page-form { display: grid; grid-template-columns: minmax(0, 1fr); gap: var(--gap); }
.poll { display: grid; grid-template-columns: minmax(0, 1fr) 6ch; align-items: center; gap: 16px; }
.poll > output { text-align: end; }
</style>
