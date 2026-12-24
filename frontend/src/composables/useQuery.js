import { computed, ref } from 'vue'
import { queryCourse } from '../api/courseApi.js'
import { clearHistory, loadHistory, recordHistory } from '../utils/history.js'

/**
 * 问答 / 检索状态：两种模式共用同一查询入口。
 * 支持限定资料范围（documentIds 为空表示全部）与最低相似度，
 * 最近提问保存在浏览器本地，不上传服务器。
 */
export function useQuery(task) {
  const question = ref('')
  const asked = ref('')
  const rawResult = ref(null)
  const result = computed({
    get: () => rawResult.value && minScore.value > 0
      ? { ...rawResult.value, hits: rawResult.value.hits.filter((h) => h.score >= minScore.value) }
      : rawResult.value,
    set: (value) => { rawResult.value = value },
  })
  const topK = ref(3)
  const openedRank = ref(null)
  const documentIds = ref([])
  const minScore = ref(0)
  const history = ref(loadHistory())

  function ask(mode, text = question.value) {
    if (!text.trim()) return
    task.run(async () => {
      rawResult.value = await queryCourse({
        question: text,
        task: mode === 'search' ? 'search' : 'answer',
        topK: topK.value,
        documentIds: documentIds.value,
        minScore: mode === 'search' ? minScore.value : 0,
      })
      asked.value = text
      openedRank.value = null
      if (mode !== 'search') {
        question.value = ''
        history.value = recordHistory(text)
      }
    })
  }

  function toggleDocument(id) {
    documentIds.value = documentIds.value.includes(id)
      ? documentIds.value.filter((item) => item !== id)
      : [...documentIds.value, id]
  }

  function clearScope() {
    documentIds.value = []
  }

  function toggleSource(rank) {
    openedRank.value = openedRank.value === rank ? null : rank
  }

  function openSource(rank) {
    openedRank.value = rank
  }

  function reset() {
    question.value = ''
    asked.value = ''
    rawResult.value = null
    openedRank.value = null
  }

  function wipeHistory() {
    history.value = clearHistory()
  }

  return {
    question, asked, result, topK, openedRank, documentIds, minScore, history,
    ask, toggleDocument, clearScope, toggleSource, openSource, reset, wipeHistory,
  }
}
