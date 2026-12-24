export async function api(path, body, method = body ? 'POST' : 'GET') {
  const json = body && !(body instanceof FormData)
  const response = await fetch('/api/' + path, {
    method, headers: json ? {'Content-Type':'application/json'} : {},
    body: json ? JSON.stringify(body) : body
  })
  const data = await response.json()
  if (!response.ok) throw new Error(data.error?.message || '请求失败')
  return data
}

export function position(loc) {
  const units = {line:'行',page:'页',paragraph:'段',slide:'张幻灯片'}
  return [loc.title, '第 ' + loc.start + (loc.end===loc.start?'':'–'+loc.end) + ' ' + units[loc.unit]]
    .filter(Boolean).join(' · ')
}
