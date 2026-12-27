import type methods from './methods.json'

export type MethodName = keyof typeof methods
export type ErrorCode = 'bad_request' | 'auth' | 'offline' | 'busy' | 'failed'

export class ApiError extends Error {
  constructor(readonly code: ErrorCode, message: string) { super(message) }
}

export interface Host {
  call<T>(method: MethodName, args?: Record<string, unknown>): Promise<T>
  on<T>(event: string, handler: (data: T) => void): () => void
}

interface QtSignal<A extends unknown[]> { connect(handler: (...args: A) => void): void }
/** `web/bridge.py` as QWebChannel shows it. */
export interface Bridge {
  call(id: number, method: string, args: string): void
  reply: QtSignal<[id: number, answer: string]>
  event: QtSignal<[event: string]>
}

declare global {
  interface Window {
    qt?: { webChannelTransport: unknown }
    QWebChannel?: new (transport: unknown, ready: (channel: { objects: Record<string, unknown> }) => void) => unknown
  }
}

const LIMIT_MS = 30_000

export function createHost(bridge: Bridge): Host {
  const waiting = new Map<number, (answer: { ok?: unknown; error?: { code: ErrorCode; message: string } }) => void>()
  const handlers = new Map<string, Set<(data: never) => void>>()
  // A late answer to a page that is gone must not fit a call of this one.
  let last = Date.now() % 1e9

  bridge.reply.connect((id, answer) => waiting.get(id)?.(JSON.parse(answer)))
  bridge.event.connect((event) => {
    const { name, data } = JSON.parse(event)
    handlers.get(name)?.forEach((handler) => handler(data as never))
  })

  return {
    call: <T>(method: MethodName, args: Record<string, unknown> = {}) => new Promise<T>((resolve, reject) => {
      const id = ++last
      const timer = setTimeout(() => {
        waiting.delete(id)
        reject(new ApiError('failed', 'The app took too long to answer.'))
      }, LIMIT_MS)
      waiting.set(id, ({ ok, error }) => {
        clearTimeout(timer)
        waiting.delete(id)
        if (error) reject(new ApiError(error.code, error.message))
        else resolve(ok as T)
      })
      bridge.call(id, method, JSON.stringify(args))
    }),
    on: <T>(event: string, handler: (data: T) => void) => {
      const group = handlers.get(event) ?? new Set()
      handlers.set(event, group.add(handler))
      return () => { group.delete(handler) }
    },
  }
}

/** Undefined in a normal browser. */
export async function connectHost(): Promise<Host | undefined> {
  const { qt, QWebChannel } = window
  if (!qt || !QWebChannel) return undefined
  return new Promise((resolve) => {
    new QWebChannel(qt.webChannelTransport, (channel) => resolve(createHost(channel.objects.host as Bridge)))
  })
}
