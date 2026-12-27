import type { RouteRecordRaw } from 'vue-router'
import { HOME } from './app.config'
import type { DataName } from './lib/data'
import FansView from './views/FansView.vue'
import HardwareView from './views/HardwareView.vue'
import KeyboardView from './views/KeyboardView.vue'
import McpView from './views/McpView.vue'
import MoreView from './views/MoreView.vue'
import NotFoundView from './views/NotFoundView.vue'
import PresetsView from './views/PresetsView.vue'
import SettingsView from './views/SettingsView.vue'

declare module 'vue-router' {
  interface RouteMeta {
    title?: string
    data?: DataName[]
  }
}

export const routes: RouteRecordRaw[] = [
  { path: '/', redirect: HOME },
  { path: '/fans', component: FansView, meta: { title: 'Fans' } },
  { path: '/presets', component: PresetsView, meta: { title: 'Presets' } },
  { path: '/keyboard', component: KeyboardView, meta: { title: 'Keyboard' } },
  { path: '/settings', component: SettingsView, meta: { title: 'Settings', data: ['settings', 'version'] } },
  { path: '/mcp', component: McpView, meta: { title: 'MCP', data: ['mcp'] } },
  { path: '/hardware', component: HardwareView, meta: { title: 'Hardware', data: ['report'] } },
  { path: '/more', component: MoreView, meta: { title: 'More' } },
  { path: '/:pathMatch(.*)*', name: 'not-found', component: NotFoundView, meta: { title: 'Page not found' } },
]
