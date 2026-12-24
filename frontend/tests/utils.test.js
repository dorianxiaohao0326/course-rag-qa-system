import assert from 'node:assert/strict'
import { test } from 'node:test'
import {
  answerStatusLabel,
  fallbackReasonLabel,
  splitCitationSegments,
} from '../src/utils/answer.js'
import { formatPosition } from '../src/utils/format.js'

test('formatPosition 渲染单点与范围位置', () => {
  assert.equal(
    formatPosition({ unit: 'page', start: 8, end: 8, title: null }),
    '第 8 页',
  )
  assert.equal(
    formatPosition({ unit: 'line', start: 3, end: 5, title: '回归测试' }),
    '回归测试 · 第 3–5 行',
  )
  assert.equal(formatPosition(null), '')
})

test('splitCitationSegments 切分文本与引用标记', () => {
  assert.deepEqual(splitCitationSegments('结论一。[1] 结论二。[12]'), [
    { type: 'text', value: '结论一。' },
    { type: 'ref', value: '[1]', number: 1 },
    { type: 'text', value: ' 结论二。' },
    { type: 'ref', value: '[12]', number: 12 },
  ])
  assert.deepEqual(splitCitationSegments(''), [])
  assert.deepEqual(splitCitationSegments(null), [])
})

test('answerStatusLabel 与 fallbackReasonLabel 映射后端枚举', () => {
  assert.equal(answerStatusLabel({ mode_used: 'online', status: 'answered' }), '在线回答')
  assert.equal(answerStatusLabel({ mode_used: 'local', status: 'refused' }), '证据不足')
  assert.equal(answerStatusLabel({ mode_used: 'local', status: 'partial' }), '部分回答')
  assert.equal(fallbackReasonLabel('TIMEOUT'), '请求超时')
  assert.equal(fallbackReasonLabel(null), null)
})
