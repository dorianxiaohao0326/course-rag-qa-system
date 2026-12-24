export const SUPPORTED_FORMATS = ['pdf', 'pptx', 'docx', 'md', 'txt']
export const MAX_FILE_BYTES = 20_000_000

/** 前端先行校验，给用户即时反馈；后端仍做同样的权威校验。 */
export function validateFile(file) {
  const fmt = file.name.split('.').pop().toLowerCase()
  if (!file.name.includes('.') || !SUPPORTED_FORMATS.includes(fmt)) {
    return '格式不支持，请使用 PDF、PPTX、DOCX、MD 或 TXT'
  }
  if (file.size > MAX_FILE_BYTES) return '文件不能超过 20 MB'
  if (!file.size) return '文件为空'
  return null
}
