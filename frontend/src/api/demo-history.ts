import type { Reading } from './api'

/** One hour of made-up readings, two seconds apart. */
const STEP = 2
let seed = 7
const random = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647 - .5 }
const LOADS = [[0, 48, 45], [500, 56, 47], [760, 71, 60], [1300, 78, 68], [1900, 63, 55], [2250, 52, 49], [2800, 58, 50], [3080, 74, 63], [3330, 69, 61], [3480, 60, 54]]
const now = Date.now() / 1000
let cpu = 48, gpu = 45, cpuFan = 3400, gpuFan = 3300
export const DEMO_HISTORY: Reading[] = Array.from({ length: 1800 }, (_, index) => {
  const second = index * STEP
  const [, hot, warm] = LOADS.filter(([from]) => from <= second).at(-1)!
  cpu += (hot - cpu) * .05 + random() * 2.4
  gpu += (warm - gpu) * .035 + random() * .8
  const goal = 3200 + Math.max(0, Math.round((cpu - 50) / 5)) * 420
  cpuFan += (goal - cpuFan) * .12
  gpuFan += (goal * 1.05 - gpuFan) * .1
  return { at: now - 3600 + second, temp: Math.round(cpu), gpu: Math.round(gpu), rpms: [Math.round(cpuFan + random() * 260), Math.round(gpuFan + random() * 260)] }
})
