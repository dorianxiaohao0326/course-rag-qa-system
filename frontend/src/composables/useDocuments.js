import { computed, ref } from 'vue'
import {
  deleteDocument,
  getDocument,
  getStats,
  ingestFile,
  listDocuments,
} from '../api/courseApi.js'
import { validateFile } from '../utils/file.js'
import sampleTesting from '../../../data/samples/软件测试.md?raw'
import sampleCycle from '../../../data/samples/生命周期.txt?raw'

const SAMPLES = [
  ['软件测试.md', sampleTesting],
  ['生命周期.txt', sampleCycle],
]

/**
 * 知识库状态：资料列表、统计、导入队列（含示例课件）、删除与片段预览。
 * 导入逐个串行提交，队列逐项展示等待/导入中/完成/重复/失败，
 * 单个失败不影响其余文件。
 */
export function useDocuments(task, { onChanged } = {}) {
  const docs = ref([])
  const stats = ref(null)
  const queue = ref([])
  const preview = ref(null) // { document, chunks, total, offset, limit }

  const totalChunks = computed(() =>
    docs.value.reduce((sum, doc) => sum + doc.chunk_count, 0),
  )
  const remainingSamples = computed(() =>
    SAMPLES.filter(([name]) => !docs.value.some((doc) => doc.filename === name)),
  )

  async function refresh() {
    const [listing, summary] = await Promise.all([listDocuments(), getStats()])
    docs.value = listing.documents
    stats.value = summary
  }

  function upload(files) {
    const list = Array.from(files)
    if (!list.length || task.busy.value) return
    queue.value = list.map((file) => ({ name: file.name, status: 'waiting', message: '' }))
    task.run(async () => {
      let success = 0
      const warnings = []
      const failed = []
      for (const [index, file] of list.entries()) {
        const item = queue.value[index]
        const problem = validateFile(file)
        if (problem) {
          item.status = 'failed'
          item.message = problem
          failed.push(file.name + ' · ' + problem)
          continue
        }
        item.status = 'uploading'
        try {
          const data = await ingestFile(file)
          warnings.push(...data.warnings.map((w) => file.name + ' · ' + w))
          item.status = data.duplicate ? 'duplicate' : 'done'
          item.message = data.duplicate
            ? '内容已存在，未重复导入'
            : `已导入 ${data.document.chunk_count} 个片段`
          success++
        } catch (e) {
          item.status = 'failed'
          item.message = e.message
          failed.push(file.name + ' · ' + e.message)
        }
      }
      await refresh()
      onChanged?.()
      task.notice.value = success
        ? '已处理 ' + success + ' 份资料。' + warnings.slice(0, 3).join('；')
        : ''
      task.error.value = failed.join('；')
    })
  }

  function loadSamples() {
    upload(
      remainingSamples.value.map(
        ([name, text]) => new File([text], name, { type: 'text/plain' }),
      ),
    )
  }

  function remove(doc) {
    if (!confirm('确认删除「' + doc.filename + '」及其全部片段？')) return
    task.run(async () => {
      await deleteDocument(doc.id)
      if (preview.value?.document.id === doc.id) preview.value = null
      await refresh()
      onChanged?.()
      task.notice.value = '已删除 ' + doc.filename
    })
  }

  function openPreview(doc, offset = 0) {
    task.run(async () => {
      preview.value = await getDocument(doc.id, offset, 10)
    })
  }

  function closePreview() {
    preview.value = null
  }

  return {
    docs, stats, queue, preview, totalChunks, remainingSamples,
    refresh, upload, loadSamples, remove, openPreview, closePreview,
  }
}
