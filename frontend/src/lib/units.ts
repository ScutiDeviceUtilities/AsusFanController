export const celsius = (value: number) => `${Math.round(value)} °C`
export const percent = (value: number) => `${Math.round(value)} %`
/** The driver counts the fan of the CPU first, then the one of the GPU. */
export const fanName = (index: number) => ['CPU fan', 'GPU fan'][index] ?? `Fan ${index + 1}`
export const rpm = (value: number) => `${Math.round(value).toLocaleString()} RPM`
