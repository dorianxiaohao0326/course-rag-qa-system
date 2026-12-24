/** 在线问答降级原因的中文说明，键与后端 reason 枚举一致。 */
export const FALLBACK_REASONS = {
  TIMEOUT: '请求超时',
  AUTH_FAILED: '认证失败',
  QUOTA: '额度或频率受限',
  INVALID_CITATION: '模型引用无效',
  PROVIDER_ERROR: '模型服务异常',
}

export function fallbackReasonLabel(reason) {
  return FALLBACK_REASONS[reason] ?? null
}

const STATUS_LABELS = {
  refused: '证据不足',
  partial: '部分回答',
  answered: '原文摘录',
}

/** 回答卡片头部的模式标识：在线回答，或本地状态说明。 */
export function answerStatusLabel(result) {
  if (!result) return ''
  if (result.mode_used === 'online') return '在线回答'
  return STATUS_LABELS[result.status] ?? '原文摘录'
}

/**
 * 把在线回答按 [n] 引用标记切成文本段与引用段，
 * 供模板把引用渲染成可点击的标记。
 * 返回 [{ type: 'text', value } | { type: 'ref', value, number }]
 */
export function splitCitationSegments(answer) {
  if (!answer) return []
  return answer
    .split(/(\[\d+\])/g)
    .filter((part) => part !== '')
    .map((part) => {
      const match = /^\[(\d+)\]$/.exec(part)
      return match
        ? { type: 'ref', value: part, number: Number(match[1]) }
        : { type: 'text', value: part }
    })
}
