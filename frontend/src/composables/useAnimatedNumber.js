import { onBeforeUnmount, ref, watch } from 'vue'

/** 数字滚动到目标值，缓出曲线；尊重系统减少动效设置。 */
export function useAnimatedNumber(source, duration = 700) {
  const display = ref(0)
  let frame = null

  watch(
    source,
    (target) => {
      const to = Number(target) || 0
      if (window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) {
        display.value = to
        return
      }
      const from = display.value
      const started = performance.now()
      cancelAnimationFrame(frame)
      const tick = (now) => {
        const progress = Math.min(1, (now - started) / duration)
        const eased = 1 - Math.pow(1 - progress, 3)
        display.value = Math.round(from + (to - from) * eased)
        if (progress < 1) frame = requestAnimationFrame(tick)
      }
      frame = requestAnimationFrame(tick)
    },
    { immediate: true },
  )

  onBeforeUnmount(() => cancelAnimationFrame(frame))
  return display
}
