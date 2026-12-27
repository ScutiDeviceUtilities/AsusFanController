import { mount } from '@vue/test-utils'
import { beforeAll, expect, it } from 'vitest'
import PowerChart from './PowerChart.vue'

beforeAll(() => { globalThis.ResizeObserver ??= class { observe() {} unobserve() {} disconnect() {} } })

it('puts the second scale on the same grid lines', () => {
  const now = Date.now() / 1000
  const line = { color: 'red', estimates: [], forecast: [] }
  const chart = mount(PowerChart, { props: {
    label: 'Both', span: 600, interval: 2, format: (value) => `${value} C`, least: 100, right: { format: (value) => `${value} RPM`, least: 1000 },
    lines: [{ ...line, id: 'cpu', name: 'CPU', points: [[now - 2, 60], [now, 70]] }, { ...line, id: 'fan', name: 'Fan', right: true, points: [[now - 2, 3000], [now, 3800]] }],
  } })
  expect(chart.findAll('svg g > text').map((text) => text.text())).toEqual(['0 C', '0 RPM', '50 C', '2000 RPM', '100 C', '4000 RPM'])
  expect(chart.attributes('aria-label')).toContain('CPU 70 C, Fan 3800 RPM')
})
