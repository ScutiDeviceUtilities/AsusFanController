<script setup lang="ts">
import { LEAST, MOST } from '../keyboard/light-ranges'
import Icon from '../ui/Icon.vue'

defineProps<{ count: number; disabled?: boolean }>()
defineEmits<{ less: []; more: [] }>()
</script>

<template>
  <div class="count" role="group" aria-label="Number of colours">
    <button class="icon-button" type="button" :disabled="disabled || count <= LEAST" aria-label="One colour less" title="Remove the narrowest colour" @click="$emit('less')"><Icon name="minus" /></button>
    <output aria-live="polite">{{ count }} colours</output>
    <button class="icon-button" type="button" :disabled="disabled || count >= MOST" aria-label="One colour more" title="Add a colour in the widest space" @click="$emit('more')"><Icon name="plus" /></button>
  </div>
</template>

<style scoped>
.count { display: flex; align-items: center; gap: 2px; color: var(--muted); }
.count > output { min-width: 9ch; text-align: center; font-variant-numeric: tabular-nums; }
</style>
