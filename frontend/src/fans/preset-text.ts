import { fanName, percent } from '../lib/units'

/** "50 % on every fan", or one speed per fan. */
export const speedsText = (speeds: number[]) => new Set(speeds).size === 1
  ? `${percent(speeds[0])} on every fan`
  : speeds.map((pct, fan) => `${fanName(fan)}: ${percent(pct)}`).join(' · ')
