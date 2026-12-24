import { computed, ref } from 'vue'
import { deleteDocument, ingestFile, listDocuments } from '../api/courseApi.js'
import sampleTesting from '../../../data/samples/软件测试.md?raw'
import sampleCycle from '../../../data/samples/生命周期.txt?raw'

const SAMPLES = [
  ['软件测试.md', sampleTesting],
  ['生命周期.txt', sampleCycle],
]

/**
 * 知识库状态：资料列表、导入（含示例课件）、删除。
 * 导入逐个文件串行提交，单个失败不影响其余文件，
 * 警告与失败原因汇总后交给 task 的提示区展示。
 */
export function useDocuments(task, { onChanged } = {}) {
  const docs = ref([])

  const totalChunks = computed(() =>
    docs.value.reduce((sum, doc) => sum + doc.chunk_count, 0),
  )
  const remainingSamples = computed(() =>
    SAMPLES.filter(([name]) => !docs.value.some((doc) => doc.filename === name)),
  )

  async function refresh() {
    docs.value = (await listDocuments()).documents
  }

  function upload(files) {
    const list = Array.from(files)
    if (!list.length) return
    task.run(async () => {
      let success = 0
      const warnings = []
      const failed = []
      for (const file of list) {
        try {
          const data = await ingestFile(file)
          warnings.push(...data.warnings.map((w) => file.name + ' · ' + w))
          success++
        } catch (e) {
          failed.push(file.name + ' · ' + e.message)
        }
      }
      await refresh()
      onChanged?.()
      task.notice.value = success
        ? '已导入 ' + success + ' 份资料。' + warnings.slice(0, 3).join('；')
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
      await refresh()
      onChanged?.()
      task.notice.value = '已删除 ' + doc.filename
    })
  }

  return { docs, totalChunks, remainingSamples, refresh, upload, loadSamples, remove }
}
