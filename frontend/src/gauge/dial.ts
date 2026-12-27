/** Two half circles, CPU left and GPU right. On a phone the dial lies on its side, CPU on top. */
export type Side = 1 | -1
export const RING = 194, BAND = 12, RPM_RING = 158
const CENTER_X = 260, CENTER_Y = 250, HALF_GAP = 13

export function dialShape(lying: boolean) {
  const turn = lying ? 90 : 0
  const center = (side: Side) => lying ? { x: CENTER_X, y: CENTER_Y - side * HALF_GAP } : { x: CENTER_X - side * HALF_GAP, y: CENTER_Y }
  /** 0 is at the bottom, 1 at the top. */
  const angle = (side: Side, share: number) => side * 180 * share + turn
  function at(side: Side, share: number, radius: number) {
    const turned = angle(side, share) * Math.PI / 180, { x, y } = center(side)
    return { x: x - radius * Math.sin(turned), y: y + radius * Math.cos(turned) }
  }
  function arc(side: Side, from: number, to: number, radius: number) {
    const start = at(side, from, radius), end = at(side, to, radius)
    return `M${start.x} ${start.y}A${radius} ${radius} 0 0 ${side > 0 ? 1 : 0} ${end.x} ${end.y}`
  }
  function tick(side: Side, share: number, from: number, to: number) {
    const start = at(side, share, from), end = at(side, share, to)
    return { x1: start.x, y1: start.y, x2: end.x, y2: end.y }
  }
  /** At its ends the scale meets the other half, so those numbers move away from it by `room`. */
  function number(side: Side, share: number, radius: number, room: number) {
    const { x, y } = at(side, share, radius), away = share < .03 || share > .97 ? side * room : 0
    return lying ? { x, y: y + 5 - away / 2 } : { x: x - away, y: y + 5 }
  }
  function hand(side: Side, share: number) {
    const { x, y } = center(side)
    return { transform: `translate(${x}px, ${y}px) rotate(${angle(side, share)}deg)` }
  }
  /** Where the text of a half stands. */
  function middle(side: Side) {
    const { x, y } = center(side)
    return lying ? { x, y: y - side * 52 } : { x: x - side * 54, y }
  }
  return { arc, at, hand, middle, number, tick }
}

/** The RPM scale starts at about half of the highest speed, because laptop fans hardly run slower. A slower fan rests at the start. */
export function rpmScale(highest: number) {
  const lowest = Math.floor(highest / 2000) * 1000, span = highest - lowest
  const step = [250, 500, 1000, 2000, 5000].find((one) => span / one <= 8) ?? 5000
  return {
    marks: Array.from({ length: Math.floor(span / step) + 1 }, (_, index) => lowest + index * step),
    share: (rpm: number) => Math.min(1, Math.max(0, (rpm - lowest) / span)),
  }
}
