/**
 * 最近提问历史：只存在浏览器 localStorage，不上传服务器。
 * storage 可注入，便于单测；无 storage 时退化为内存数组。
 */
const KEY = 'courseqa-history'
const MAX = 12

function defaultStorage() {
  try {
    return globalThis.localStorage ?? null
  } catch {
    return null
  }
}

export function loadHistory(storage = defaultStorage()) {
  if (!storage) return []
  try {
    const value = JSON.parse(storage.getItem(KEY) || '[]')
    return Array.isArray(value) ? value.filter((item) => typeof item === 'string') : []
  } catch {
    return []
  }
}

export function recordHistory(question, storage = defaultStorage()) {
  const text = question.trim()
  if (!text) return loadHistory(storage)
  const next = [text, ...loadHistory(storage).filter((item) => item !== text)].slice(0, MAX)
  try {
    storage?.setItem(KEY, JSON.stringify(next))
  } catch {
    // 存储不可用时不影响提问本身。
  }
  return next
}

export function clearHistory(storage = defaultStorage()) {
  try {
    storage?.removeItem(KEY)
  } catch {
    // 同上。
  }
  return []
}
