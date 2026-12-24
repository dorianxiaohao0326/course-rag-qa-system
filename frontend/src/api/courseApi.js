import { request } from './http.js'

/**
 * 课程问答 API：与 docs/02-architecture.md 第 4 节契约一一对应。
 * 每个函数只负责拼路径与参数，不持有状态。
 */

export function listDocuments() {
  return request('documents')
}

export function ingestFile(file) {
  const body = new FormData()
  body.append('file', file)
  return request('ingest', { body })
}

export function deleteDocument(id) {
  return request('documents/' + id, { method: 'DELETE' })
}

export function queryCourse({ question, task, topK }) {
  return request('query', { body: { question, task, top_k: topK } })
}

export function getConfig() {
  return request('config')
}

export function patchConfig(patch) {
  return request('config', { method: 'PATCH', body: patch })
}

export function fetchModels(draft) {
  return request('config/models', { body: { ...draft, consent: true } })
}

export function testConnection(draft) {
  return request('config/test', { body: { ...draft, consent: true } })
}
