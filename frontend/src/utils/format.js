const UNITS = { line: '行', page: '页', paragraph: '段', slide: '张幻灯片' }

/** 把后端 location 对象格式化成「标题 · 第 3–5 行」这样的引用位置。 */
export function formatPosition(location) {
  if (!location) return ''
  const range =
    '第 ' +
    location.start +
    (location.end === location.start ? '' : '–' + location.end) +
    ' ' +
    (UNITS[location.unit] ?? location.unit)
  return [location.title, range].filter(Boolean).join(' · ')
}

/** 大数字缩写：12345 → 1.2万，1234 → 1,234。 */
export function formatCount(value) {
  const n = Number(value) || 0
  if (n >= 10000) return (n / 10000).toFixed(1).replace(/\.0$/, '') + '万'
  return n.toLocaleString('zh-CN')
}

/** ISO 时间 → 本地日期，如 2026年12月24日。 */
export function formatDate(iso) {
  if (!iso) return ''
  const date = new Date(iso)
  if (Number.isNaN(date.getTime())) return ''
  return `${date.getFullYear()}年${date.getMonth() + 1}月${date.getDate()}日`
}
