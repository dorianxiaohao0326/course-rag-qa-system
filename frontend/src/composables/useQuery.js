import { ref } from 'vue'
import { queryCourse } from '../api/courseApi.js'

/**
 * 问答 / 检索状态：两种模式共用同一查询入口，
 * task='answer' 走问答，task='search' 只看召回证据。
 */
export function useQuery(task) {
  const question = ref('')
  const asked = ref('')
  const result = ref(null)
  const topK = ref(3)
  const openedRank = ref(null)

  function ask(mode, text = question.value) {
    if (!text.trim()) return
    task.run(async () => {
      result.value = await queryCourse({
        question: text,
        task: mode === 'search' ? 'search' : 'answer',
        topK: topK.value,
      })
      asked.value = text
      openedRank.value = null
      question.value = ''
    })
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
    result.value = null
    openedRank.value = null
  }

  return { question, asked, result, topK, openedRank, ask, toggleSource, openSource, reset }
}
