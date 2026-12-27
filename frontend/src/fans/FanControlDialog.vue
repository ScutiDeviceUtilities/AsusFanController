<script setup lang="ts">
import { ref, useId } from 'vue'
import type { EngineState } from '../api/api'
import AppDialog from '../ui/AppDialog.vue'
import Icon from '../ui/Icon.vue'
import ModeBadge from './ModeBadge.vue'
import ModeTabs from './ModeTabs.vue'
import { inUse } from './useEngine'

/** The fan control on a phone: a row that names the mode in use and opens the dialog. */
defineProps<{ engine: EngineState; disabled?: boolean }>()
const id = useId()
const open = ref(false)
</script>

<template>
  <div>
    <ul class="list-group">
      <li>
        <button type="button" aria-haspopup="dialog" @click="open = true">
          <Icon name="fan" /><span class="grow">Fan control<span class="hint">In use: {{ inUse(engine) }}</span></span><Icon name="chevron" />
        </button>
      </li>
    </ul>
    <AppDialog v-model:open="open" :labelledby="id" data-size="large">
      <div class="row title-row">
        <h2 :id="id" class="grow">Fan control</h2>
        <button class="icon-button modal-close" type="button" data-close autofocus aria-label="Close" title="Close" @click="open = false"><Icon name="close" /></button>
      </div>
      <div class="dialog-body">
        <div><ModeBadge :engine="engine" :disabled="disabled" /></div>
        <!-- Opens on the mode in use every time. -->
        <ModeTabs v-if="open" :engine="engine" :disabled="disabled" />
      </div>
    </AppDialog>
  </div>
</template>

<style scoped>
.list-group button { min-height: 60px; padding-inline: var(--gutter); font-size: 15px; font-weight: 600; }
.list-group .icon { color: var(--muted); }
.hint { display: block; font-weight: 400; }
.title-row { flex-wrap: nowrap; }
h2 { margin: 0; }
.dialog-body { grid-template-columns: minmax(0, 1fr); }
</style>
