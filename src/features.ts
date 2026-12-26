export const groups = [
  {
    name: 'Heart rate & events',
    short: 'Heart rate',
    start: 0,
    end: 7,
    hint: 'Use the baseline in beats per minute and normalized event rates per second.',
  },
  {
    name: 'Variability',
    short: 'Variability',
    start: 7,
    end: 11,
    hint: 'Enter percentages on a 0–100 scale and the two mean variability values.',
  },
  {
    name: 'Heart rate histogram',
    short: 'Histogram',
    start: 11,
    end: 21,
    hint: 'Enter whole numbers. Width is the difference between the maximum and minimum.',
  },
]
export const descriptions = [
  'Baseline fetal heart rate in beats per minute.',
  'Accelerations per second of recording.',
  'Detected fetal movements per second.',
  'Uterine contractions per second.',
  'Light decelerations per second.',
  'Severe decelerations per second.',
  'Prolonged decelerations per second.',
  'Percentage of time with abnormal short-term variability.',
  'Mean short-term variability in the source data.',
  'Percentage of time with abnormal long-term variability.',
  'Mean long-term variability in the source data.',
  'Span from the lowest to the highest histogram value.',
  'Lowest value in the heart rate histogram.',
  'Highest value in the heart rate histogram.',
  'Number of peaks in the histogram.',
  'Number of histogram bins with zero counts.',
  'Most frequent histogram value.',
  'Average of the histogram values.',
  'Middle value of the ordered distribution.',
  'Spread of histogram values around the mean.',
  'Asymmetry code. Use −1 for left, 0 for symmetric or 1 for right.',
]
export function limits(i: number) {
  const rate = i >= 1 && i <= 6
  const min = i === 20 ? -1 : i === 0 ? 1 : 0
  const max = rate || i === 20 ? 1 : i === 7 || i === 9 ? 100 : i === 19 ? 10000 : 300
  const decimal = rate || i === 8 || i === 10
  const unit = i === 0 ? 'bpm' : rate ? '/s' : i === 7 || i === 9 ? '%' : ''
  return { min, max, decimal, unit }
}
export function check(i: number, v: string[]) {
  const { min, max, decimal } = limits(i),
    s = v[i].trim(),
    n = Number(s)
  if (!s) return 'Required'
  if (!/^-?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?$/i.test(s) || !Number.isFinite(n)) return 'Enter a number'
  if (n < min || n > max) return `Use ${min} to ${max}`
  if (!decimal && !Number.isInteger(n)) return 'Use a whole number'
  if (i === 11 && v[12] && v[13] && +v[13] - +v[12] !== n) return 'Use maximum minus minimum'
  if (i === 13 && v[12] && n < +v[12]) return 'Maximum must be at least the minimum'
  return ''
}
