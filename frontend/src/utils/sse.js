/**
 * 增量解析 Server-Sent Events 文本流。
 * 传入累积缓冲区，返回已完整收到的事件与剩余未完整部分。
 * 事件格式：event: <name>\ndata: <json>\n\n
 */
export function parseSseBuffer(buffer) {
  const events = []
  let rest = buffer.replace(/\r\n/g, '\n')
  let boundary
  while ((boundary = rest.indexOf('\n\n')) !== -1) {
    const block = rest.slice(0, boundary)
    rest = rest.slice(boundary + 2)
    let name = 'message'
    const dataLines = []
    for (const line of block.split('\n')) {
      if (line.startsWith('event:')) name = line.slice(6).trim()
      else if (line.startsWith('data:')) dataLines.push(line.slice(5).trim())
    }
    if (!dataLines.length) continue
    try {
      events.push({ event: name, data: JSON.parse(dataLines.join('\n')) })
    } catch {
      // 单个坏事件不中断整条流。
    }
  }
  return { events, rest }
}
