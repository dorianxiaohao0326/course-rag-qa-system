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
