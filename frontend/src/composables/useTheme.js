import { ref } from 'vue'

const KEY = 'courseqa-theme'

function initialTheme() {
  try {
    const saved = localStorage.getItem(KEY)
    if (saved === 'dark' || saved === 'light') return saved
  } catch {
    // 存储不可用时跟随系统。
  }
  return globalThis.matchMedia?.('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
}

/** 深色模式：切换 html[data-theme]，选择保存在浏览器本地。 */
export function useTheme() {
  const theme = ref(initialTheme())

  function apply() {
    document.documentElement.dataset.theme = theme.value
    try {
      localStorage.setItem(KEY, theme.value)
    } catch {
      // 同上，不影响切换本身。
    }
  }

  function toggle() {
    theme.value = theme.value === 'dark' ? 'light' : 'dark'
    apply()
  }

  apply()
  return { theme, toggle }
}
