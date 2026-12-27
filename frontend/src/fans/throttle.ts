export const EVERY_MS = 100

/** Sends at most once per `every` ms, and always the last value. */
export function throttle<T>(send: (value: T) => void, every = EVERY_MS) {
  let waiting: { value: T } | undefined
  let timer: ReturnType<typeof setTimeout> | undefined
  function next() {
    timer = undefined
    if (!waiting) return
    const { value } = waiting
    waiting = undefined
    timer = setTimeout(next, every)
    send(value)
  }
  return (value: T) => {
    waiting = { value }
    if (!timer) next()
  }
}
