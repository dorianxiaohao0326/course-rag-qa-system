import { ref } from 'vue'
import { parseSseBuffer } from '../utils/sse.js'
import { clearHistory, loadHistory, recordHistory } from '../utils/history.js'

const AGENT_URL = '/api/agent/stream'
let nextId = 1

/**
 * RAG Agent 对话状态：多轮消息、流式增量、执行步骤与停止生成。
 * 历史消息随请求发给后端做上下文补全，只包含本轮对话内容。
 */
export function useAgent(task) {
  const messages = ref([])
  const streaming = ref(false)
  const history = ref(loadHistory())
  let controller = null

  function conversationHistory() {
    return messages.value
      .filter((m) => m.content && (m.role === 'user' || ['answered', 'partial'].includes(m.status)))
      .slice(-6)
      .filter((m, i, arr) => i > 0 || m.role === 'user' || arr.length === 1)
      .map((m) => ({ role: m.role, content: m.content }))
  }

  async function send(text, { topK = 5, documentIds = [] } = {}) {
    const question = text.trim()
    if (!question || streaming.value) return
    const historyPayload = conversationHistory()
    messages.value.push({ id: nextId++, role: 'user', content: question })
    const reply = {
      id: nextId++,
      role: 'assistant',
      content: '',
      steps: [],
      tools: [],
      verification: null,
      hits: [],
      citations: [],
      followups: [],
      status: 'streaming',
      modeUsed: null,
      reason: null,
      elapsedMs: null,
    }
    messages.value.push(reply)
    const live = messages.value[messages.value.length - 1]
    streaming.value = true
    controller = new AbortController()
    try {
      const response = await fetch(AGENT_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          question,
          top_k: topK,
          document_ids: documentIds.length ? documentIds : undefined,
          history: historyPayload,
        }),
        signal: controller.signal,
      })
      if (!response.ok || !response.body) {
        let message = `请求失败（HTTP ${response.status}）`
        try {
          message = (await response.json())?.error?.message || message
        } catch {
          // 保留通用提示。
        }
        throw new Error(message)
      }
      const reader = response.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''
      for (;;) {
        const { done, value } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })
        const parsed = parseSseBuffer(buffer)
        buffer = parsed.rest
        for (const { event, data } of parsed.events) applyEvent(live, event, data)
      }
      buffer += decoder.decode()
      if (buffer.trim()) {
        const tail = parseSseBuffer(buffer + '\n\n')
        for (const { event, data } of tail.events) applyEvent(live, event, data)
      }
      if (live.status === 'streaming') live.status = 'done'
      history.value = recordHistory(question)
    } catch (error) {
      if (error.name === 'AbortError') {
        live.status = 'stopped'
        if (!live.content) live.content = '已停止生成。'
      } else {
        live.status = 'error'
        live.content = live.content || error.message
        task.error.value = error.message
      }
    } finally {
      streaming.value = false
      controller = null
    }
  }

  function applyEvent(reply, event, data) {
    if (event === 'step') {
      const existing = reply.steps.find((step) => step.id === data.id)
      if (existing) Object.assign(existing, data)
      else reply.steps.push(data)
    } else if (event === 'tool') {
      reply.tools.push(data)
    } else if (event === 'sources') {
      reply.hits = data.hits
    } else if (event === 'delta') {
      reply.content += data.text
    } else if (event === 'replace') {
      reply.content = data.text
      reply.reason = data.reason
    } else if (event === 'done') {
      reply.content = data.answer
      reply.status = data.status
      reply.modeUsed = data.mode_used
      reply.reason = data.reason
      reply.citations = data.citations
      try {
        const traces = JSON.parse(localStorage.getItem('courseqa-traces') || '{}')
        for (const hit of reply.hits) {
          if (hit.document_id) traces[hit.document_id] = (traces[hit.document_id] || 0) + 1
        }
        localStorage.setItem('courseqa-traces', JSON.stringify(traces))
      } catch { /* 本地存储不可用时忽略 */ }
      reply.followups = data.followups ?? []
      reply.elapsedMs = data.elapsed_ms
      reply.verification = data.verification ?? null
    } else if (event === 'error') {
      reply.status = 'error'
      task.error.value = data.message
    }
  }

  function stop() {
    controller?.abort()
  }

  function clear() {
    stop()
    messages.value = []
  }

  function wipeHistory() {
    history.value = clearHistory()
  }

  return { messages, streaming, history, send, stop, clear, wipeHistory }
}
