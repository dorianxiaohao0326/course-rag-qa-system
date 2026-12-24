/**
 * HTTP 层：统一请求同源 /api，并把后端错误契约
 * { error: { code, message, field } } 映射成可展示的 Error。
 * 业务代码不直接调用 fetch，只走 courseApi。
 */
export async function request(path, { method, body } = {}) {
  const isForm = body instanceof FormData
  const response = await fetch('/api/' + path, {
    method: method ?? (body ? 'POST' : 'GET'),
    headers: body && !isForm ? { 'Content-Type': 'application/json' } : {},
    body: body && !isForm ? JSON.stringify(body) : body,
  })

  let data = null
  try {
    data = await response.json()
  } catch {
    // 非 JSON 响应（例如代理错误页）走下面的通用提示。
  }
  if (!response.ok) {
    const error = new Error(data?.error?.message || `请求失败（HTTP ${response.status}）`)
    error.code = data?.error?.code ?? null
    error.field = data?.error?.field ?? null
    error.status = response.status
    throw error
  }
  return data
}
