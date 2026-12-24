import { ref } from 'vue'

/**
 * 全局异步任务状态：同一时刻只跑一个任务，
 * 统一承载 busy / 成功提示 / 错误提示，供 NoticeBar 展示。
 * 各业务 composable 通过 run() 执行自己的异步工作。
 */
export function useAsyncTask() {
  const busy = ref(false)
  const notice = ref('')
  const error = ref('')

  async function run(work) {
    if (busy.value) return
    busy.value = true
    notice.value = ''
    error.value = ''
    try {
      await work()
    } catch (e) {
      error.value = e.message
    } finally {
      busy.value = false
    }
  }

  function clearMessages() {
    notice.value = ''
    error.value = ''
  }

  return { busy, notice, error, run, clearMessages }
}
