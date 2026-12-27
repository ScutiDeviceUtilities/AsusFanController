<script setup lang="ts">
import type { EngineState } from '../api/api'
import { inUse } from './useEngine'

defineProps<{ engine: EngineState; disabled?: boolean }>()
</script>

<template>
  <span class="badge" :class="{ positive: !disabled }"><span>In use: {{ inUse(engine) }}</span></span>
</template>

<style scoped>
.badge { min-width: 0; max-width: 100%; }
.badge > span { min-width: 0; overflow: hidden; text-overflow: ellipsis; }
</style>
