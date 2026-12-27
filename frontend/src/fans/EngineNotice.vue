<script setup lang="ts">
import AlertBox from '../ui/AlertBox.vue'
import { useEngine } from './useEngine'

const { loading, engine } = useEngine()
</script>

<template>
  <AlertBox v-if="!loading && !engine" tone="error" title="Fan engine is not running">
    It should start again within a minute, and this page connects by itself. Until then the fans may keep their last speed.
  </AlertBox>
  <AlertBox v-else-if="engine && !engine.ready" tone="warning" title="The fan driver is not ready yet">The engine keeps trying. {{ engine.error }}</AlertBox>
  <AlertBox v-else-if="engine?.error" tone="warning">{{ engine.error }}</AlertBox>
  <AlertBox v-if="engine?.heatGuard" tone="warning" title="Too hot: all fans run at full speed">Your own speeds return when the CPU is below 80 °C.</AlertBox>
</template>
