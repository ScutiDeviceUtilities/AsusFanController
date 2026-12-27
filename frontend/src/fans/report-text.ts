import type { EngineState, HardwareReport } from '../api/api'
import { celsius, fanName, percent, rpm } from '../lib/units'

export const reportFacts = ({ model, bios, driver, fans }: HardwareReport) => [
  { name: 'Model', value: model || 'Not known' },
  { name: 'BIOS version', value: bios || 'Not known' },
  { name: 'Fans', value: Array.from({ length: fans }, (_, index) => fanName(index)).join(', ') || 'None found' },
  { name: 'ASUS fan driver', value: driver ? 'Installed' : 'Not found', hint: driver ? '' : 'Install MyASUS, which brings the driver.' },
]

function gpuLine({ hasGpuSensor, gpuTemp }: EngineState) {
  if (!hasGpuSensor) return 'no NVIDIA GPU found'
  return gpuTemp === null ? 'off' : celsius(gpuTemp)
}

export function reportText(report: HardwareReport, engine?: EngineState): string {
  const now = engine?.ready ? [
    `Mode: ${engine.mode}`,
    `CPU: ${engine.temp === null ? 'no reading' : celsius(engine.temp)}`,
    `GPU: ${gpuLine(engine)}`,
    `Heat guard: ${engine.heatGuard ? 'on' : 'off'}`,
    `Keyboard light: ${engine.lighting.enabled ? engine.lighting.error || 'on' : 'off'}`,
    ...engine.fans.map((fan, index) => `${fanName(index)}: ${rpm(fan.rpm)}, ${percent(fan.pct)}${fan.estimated ? ' (estimated)' : ''}`),
  ] : []
  return [
    ...reportFacts(report).map(({ name, value }) => `${name}: ${value}`),
    ...now,
    ...report.answers.map(({ name, raw }) => `${name} = ${raw}`),
    ...(report.error ? [`Error: ${report.error}`] : []),
  ].join('\n')
}
