<script setup lang="ts">
import type { EngineState } from '../api/api'
import ModeBadge from './ModeBadge.vue'
import ModeTabs from './ModeTabs.vue'

defineProps<{ engine: EngineState; disabled?: boolean }>()
</script>

<template>
  <section class="panel" aria-label="Fan control">
    <div class="head"><h3>Fan control</h3><ModeBadge :engine="engine" :disabled="disabled" /></div>
    <ModeTabs :engine="engine" :disabled="disabled" />
  </section>
</template>
