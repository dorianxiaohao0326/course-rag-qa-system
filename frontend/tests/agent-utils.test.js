import assert from 'node:assert/strict'
import { test } from 'node:test'
import { validateFile } from '../src/utils/file.js'
import { formatCount, formatDate } from '../src/utils/format.js'
import { splitHighlight } from '../src/utils/highlight.js'
import { clearHistory, loadHistory, recordHistory } from '../src/utils/history.js'
import { parseSseBuffer } from '../src/utils/sse.js'

test('parseSseBuffer 增量解析完整事件并保留残片', () => {
  const first = parseSseBuffer('event: step\ndata: {"id":"plan"}\n\nevent: delta\ndata: {"te')
  assert.deepEqual(first.events, [{ event: 'step', data: { id: 'plan' } }])
  const second = parseSseBuffer(first.rest + 'xt":"你好"}\n\n')
  assert.deepEqual(second.events, [{ event: 'delta', data: { text: '你好' } }])
  assert.equal(second.rest, '')
})

test('splitHighlight 长词优先且大小写不敏感', () => {
  const segments = splitHighlight('回归测试与测试，TF-IDF 检索', ['测试', '回归测试', 'tf-idf'])
  assert.deepEqual(
    segments.filter((s) => s.hit).map((s) => s.text),
    ['回归测试', '测试', 'TF-IDF'],
  )
  assert.equal(segments.map((s) => s.text).join(''), '回归测试与测试，TF-IDF 检索')
  assert.deepEqual(splitHighlight('原文', []), [{ text: '原文', hit: false }])
})

test('history 记录去重、限长与清空', () => {
  const store = new Map()
  const storage = {
    getItem: (k) => store.get(k) ?? null,
    setItem: (k, v) => store.set(k, v),
    removeItem: (k) => store.delete(k),
  }
  recordHistory('什么是回归测试？', storage)
  recordHistory('黑盒测试是什么？', storage)
  const next = recordHistory('什么是回归测试？', storage)
  assert.deepEqual(next, ['什么是回归测试？', '黑盒测试是什么？'])
  assert.deepEqual(loadHistory(storage), next)
  assert.deepEqual(clearHistory(storage), [])
  assert.deepEqual(loadHistory(storage), [])
})

test('validateFile 校验格式、大小与空文件', () => {
  assert.equal(validateFile({ name: '课件.pdf', size: 100 }), null)
  assert.match(validateFile({ name: '课件.exe', size: 100 }), /格式不支持/)
  assert.match(validateFile({ name: '课件.pdf', size: 21_000_000 }), /20 MB/)
  assert.match(validateFile({ name: '课件.pdf', size: 0 }), /为空/)
})

test('formatCount 与 formatDate', () => {
  assert.equal(formatCount(12345), '1.2万')
  assert.equal(formatCount(10000), '1万')
  assert.equal(formatCount(1234), '1,234')
  assert.equal(formatDate('2026-12-24T06:00:00Z'), '2026年12月24日')
  assert.equal(formatDate(null), '')
})
