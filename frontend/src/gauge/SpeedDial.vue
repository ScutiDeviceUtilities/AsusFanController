<script setup lang="ts">
import { computed, useId } from 'vue'
import type { LightRange } from '../api/api'
import { shownColor } from '../keyboard/light-ranges'
import { celsius, rpm as inRpm } from '../lib/units'
import { narrow } from '../ui/narrow'
import { BAND, dialShape, RING, RPM_RING, rpmScale } from './dial'
import type { Side } from './dial'
import { colorAt } from './gauge-colors'

/** `none` stands in for a temperature that is not known. */
export interface DialChip { name: string; temp: number | null; none: string; rpm?: number; speed?: string }
const props = defineProps<{ chips: DialChip[]; colors: LightRange[]; minRpm: number; maxRpm: number; loading?: boolean }>()

const HAND = 106
const id = useId()
const share = (value: number) => Math.min(1, Math.max(0, value))
const shape = computed(() => dialShape(narrow.value))
const scale = computed(() => rpmScale(props.minRpm, props.maxRpm))
const slices = computed(() => Array.from({ length: 100 }, (_, n) => shownColor(colorAt(props.colors, n + .5))))
const halves = computed(() => props.chips.slice(0, 2).map((chip, index) => {
  const side: Side = index ? -1 : 1
  return { ...chip, percent: chip.speed, side, clip: `${id}-face-${index}`, heat: chip.temp === null ? null : share(chip.temp / 100), speed: chip.rpm === undefined ? null : scale.value.share(chip.rpm) }
}))
type Half = (typeof halves.value)[number]
const lit = (half: Half, n: number) => half.heat !== null && n < half.heat * 100
/** The numbers near a hand light up. */
const near = (at: number, now: number | null) => now === null ? .55 : Math.max(.55, 1 - Math.abs(at - now) * 4)
const spoken = ({ name, temp, none, rpm, speed }: DialChip) =>
  `${name}: ${temp === null ? none : celsius(temp)}${rpm === undefined ? '' : `, fan ${inRpm(rpm)}`}${speed ? `, ${speed}` : ''}`
</script>

<template>
  <section class="panel dial" aria-label="Temperatures and fan speeds" :aria-busy="loading || undefined">
    <ul v-if="!loading" class="sr-only"><li v-for="chip in chips" :key="chip.name">{{ spoken(chip) }}</li></ul>
    <svg viewBox="18 8 484 484" :class="{ loading }" aria-hidden="true">
      <defs>
        <filter :id="`${id}-glow`" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="9" /></filter>
        <filter :id="`${id}-air`" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="26" /></filter>
        <linearGradient v-for="kind in ['heat', 'speed']" :id="`${id}-${kind}`" :key="kind" :class="kind" gradientUnits="userSpaceOnUse" x1="0" :y1="HAND" x2="0" :y2="HAND + 44"><stop offset="0" stop-opacity="0" /><stop offset="1" /></linearGradient>
        <clipPath v-for="{ clip, side } in halves" :id="clip" :key="clip"><path :d="`${shape.arc(side, 0, 1, RING + BAND / 2 + 5)}Z`" /></clipPath>
      </defs>
      <g v-for="half in halves" :key="half.name">
        <path class="face" :d="`${shape.arc(half.side, 0, 1, RING + BAND / 2 + 5)}Z`" />
        <g v-if="half.heat !== null" :clip-path="`url(#${half.clip})`"><circle class="air" :cx="shape.at(half.side, half.heat, RING).x" :cy="shape.at(half.side, half.heat, RING).y" r="62" :style="{ fill: shownColor(colorAt(colors, half.temp!)) }" :filter="`url(#${id}-air)`" /></g>

        <g class="dim"><path v-for="(color, n) in slices" :key="n" class="band" :d="shape.arc(half.side, n / 100, Math.min(1, (n + 1.25) / 100), RING)" :style="{ stroke: color }" /></g>
        <g v-for="kind in ['glow', 'light']" :key="kind" :class="kind" :filter="kind === 'glow' ? `url(#${id}-glow)` : undefined">
          <path v-for="(color, n) in slices" :key="n" class="band" :class="{ off: !lit(half, n) }" :d="shape.arc(half.side, n / 100, Math.min(1, (n + (lit(half, n + 1) ? 1.25 : 1)) / 100), RING)" :style="{ stroke: color }" />
        </g>
        <line v-for="n in 51" :key="`t${n}`" class="tick" :class="{ major: n % 5 === 1, lit: half.temp !== null && (n - 1) * 2 <= half.temp }" v-bind="shape.tick(half.side, (n - 1) / 50, RING - BAND / 2 - 5, RING - BAND / 2 - (n % 5 === 1 ? 15 : 10))" />
        <text v-for="n in 6" :key="`c${n}`" class="outer" :style="{ opacity: near((n - 1) / 5, half.heat) }" v-bind="shape.number(half.side, (n - 1) / 5, RING + 27, n === 6 ? 14 : 5)">{{ (n - 1) * 20 }}</text>

        <path class="track" :d="shape.arc(half.side, 0, 1, RPM_RING)" />
        <path v-if="half.speed" class="flow" :d="shape.arc(half.side, 0, 1, RPM_RING)" pathLength="100" :stroke-dasharray="`${half.speed * 100} 200`" />
        <text v-for="mark in scale.marks" :key="`r${mark}`" class="inner" :style="{ opacity: near(scale.share(mark), half.speed) }" v-bind="shape.number(half.side, scale.share(mark), RPM_RING - 16, 9)">{{ mark / 1000 }}</text>

        <path v-if="half.speed !== null" class="hand" :d="`M-3.2 ${HAND}L-1.8 ${RPM_RING - 6}A1.8 1.8 0 0 0 1.8 ${RPM_RING - 6}L3.2 ${HAND}Z`" :fill="`url(#${id}-speed)`" :style="shape.hand(half.side, half.speed)" />
        <path v-if="half.heat !== null" class="hand" :d="`M-3.6 ${HAND}L-1.8 ${RING + 9}A1.8 1.8 0 0 0 1.8 ${RING + 9}L3.6 ${HAND}Z`" :fill="`url(#${id}-heat)`" :style="shape.hand(half.side, half.heat)" />

        <text class="name" :x="shape.middle(half.side).x" :y="shape.middle(half.side).y - 30">{{ half.name }}</text>
        <text class="temp" :class="{ small: half.temp === null || half.temp >= 100 }" :x="shape.middle(half.side).x + (half.temp === null ? 0 : 5)" :y="shape.middle(half.side).y + 11">{{ loading ? '–' : half.temp === null ? half.none : `${Math.round(half.temp)}°` }}</text>
        <text v-if="half.rpm !== undefined" class="rpm" :x="shape.middle(half.side).x" :y="shape.middle(half.side).y + 31">{{ half.rpm.toLocaleString() }}<tspan class="unit" dx="3">RPM</tspan></text>
        <text v-if="half.percent && !narrow" class="unit" :x="shape.middle(half.side).x" :y="shape.middle(half.side).y + 47">{{ half.percent }}</text>
      </g>
    </svg>
    <p class="key" aria-hidden="true"><span><i />°C, outer scale</span><span><i class="short" />RPM × 1,000, inner scale</span></p>
  </section>
</template>

<style scoped>
.dial { align-content: center; justify-items: center; gap: 8px; }
svg { display: block; width: 100%; max-width: 560px; overflow: visible; }
svg.loading { animation: skeleton 1.2s ease-in-out infinite; }
@keyframes skeleton { 50% { opacity: .45; } }
.face { fill: var(--panel); stroke: var(--line); }
.air { opacity: .2; transition: cx .8s, cy .8s, fill .8s; }
.band { fill: none; stroke-width: 12; transition: opacity .5s; }
.band.off { opacity: 0; }
.dim { opacity: .2; }
.glow { opacity: .5; }
.tick { stroke: var(--muted); stroke-width: 1; opacity: .35; transition: opacity .5s; }
.tick.major { stroke: var(--text); stroke-width: 1.6; opacity: .5; }
.tick.lit { opacity: .95; }
text { fill: var(--text); text-anchor: middle; font-weight: 600; font-variant-numeric: tabular-nums; }
.outer { font-size: 15px; transition: opacity .8s; }
.inner { fill: var(--accent); font-size: 12px; transition: opacity .8s; }
.track, .flow { fill: none; stroke: var(--line); stroke-width: 3; }
.flow { stroke: var(--accent); transition: stroke-dasharray .8s cubic-bezier(.3, .9, .3, 1); }
/* Keeps its layer: Chromium otherwise adds and drops one on each reading, and the text after the dial flickers. */
.hand { transition: transform .8s cubic-bezier(.3, .9, .3, 1); will-change: transform; }
.heat stop { stop-color: var(--text); }
.speed stop { stop-color: var(--accent); }
.name { fill: var(--muted); font-size: 13px; letter-spacing: .08em; }
.temp { font-size: 42px; letter-spacing: -.03em; }
.temp.small { font-size: 34px; }
.rpm { fill: var(--accent); font-size: 15px; }
.unit { fill: var(--muted); font-size: 10px; font-weight: 500; }
.key { display: flex; flex-wrap: wrap; justify-content: center; gap: 4px 24px; color: var(--muted); font-size: 12px; }
.key > span { display: flex; align-items: center; gap: 8px; }
.key i { width: 18px; height: 3px; border-radius: 999px; background: var(--text); }
.key .short { width: 11px; background: var(--accent); }
</style>
