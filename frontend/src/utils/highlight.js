/**
 * 把文本按命中词切成普通段与高亮段，供证据原文标出 matched_terms。
 * 词按长度优先匹配，避免短词抢占长词；大小写不敏感。
 * 返回 [{ text, hit }]
 */
export function splitHighlight(text, terms = []) {
  if (!text) return []
  const needles = [...new Set(terms.filter(Boolean))].sort((a, b) => b.length - a.length)
  if (!needles.length) return [{ text, hit: false }]

  const lower = text.toLowerCase()
  const segments = []
  let cursor = 0
  while (cursor < text.length) {
    let best = null
    for (const needle of needles) {
      const index = lower.indexOf(needle.toLowerCase(), cursor)
      if (index !== -1 && (!best || index < best.index)) {
        best = { index, length: needle.length }
      }
    }
    if (!best) break
    if (best.index > cursor) {
      segments.push({ text: text.slice(cursor, best.index), hit: false })
    }
    segments.push({ text: text.slice(best.index, best.index + best.length), hit: true })
    cursor = best.index + best.length
  }
  if (cursor < text.length) segments.push({ text: text.slice(cursor), hit: false })
  return segments
}
