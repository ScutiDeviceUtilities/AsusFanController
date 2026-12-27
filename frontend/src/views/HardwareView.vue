<script setup lang="ts">
import { computed } from 'vue'
import { useEngine } from '../fans/useEngine'
import { reportFacts, reportText } from '../fans/report-text'
import { useData } from '../lib/data'
import AlertBox from '../ui/AlertBox.vue'
import CodeBlock from '../ui/CodeBlock.vue'
import RetryButton from '../ui/RetryButton.vue'

const { data, error, restart } = useData('report')
const { engine } = useEngine()
const facts = computed(() => data.value ? reportFacts(data.value) : [])
const text = computed(() => data.value ? reportText(data.value, engine.value) : '')
</script>

<template>
  <div class="page">
    <h2 class="sr-only">Hardware</h2>
    <p class="muted">What the app found on this laptop. Reading it changes nothing.</p>
    <p v-if="error" class="error" role="alert">{{ data ? 'Refresh failed, showing the older report.' : '' }} {{ error }} <RetryButton :retry="restart" /></p>
    <template v-if="data">
      <AlertBox v-if="data.error" tone="warning" title="The fan driver did not answer everything">{{ data.error }}</AlertBox>
      <section class="panel">
        <h3>Laptop</h3>
        <dl>
          <div v-for="{ name, value, hint } in facts" :key="name"><dt class="muted">{{ name }}</dt><dd>{{ value }}<span v-if="hint" class="hint">{{ hint }}</span></dd></div>
        </dl>
      </section>
      <section class="panel">
        <h3>Report</h3>
        <p class="muted line">Copy this when the fans do not act as they should. It holds no serial number, user name or PC name.</p>
        <CodeBlock :text="text" label="Copy the report" />
      </section>
    </template>
    <div v-else-if="!error" class="skeleton room" aria-hidden="true" />
    <p class="sr-only" role="status">{{ data || error ? '' : 'Reading the hardware…' }}</p>
  </div>
</template>

<style scoped>
.line { margin: 0; }
.room { min-height: 320px; }
dl { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 240px), 1fr)); gap: 16px 24px; margin: 0; }
dt { font-size: 14px; }
dd { margin: 0; overflow-wrap: anywhere; }
.hint { display: block; }
</style>
