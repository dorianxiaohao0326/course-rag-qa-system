<script setup>
import { computed } from 'vue'
import { CircleAlert, LoaderCircle } from '@lucide/vue'

const props = defineProps({
  busy: Boolean,
  notice: { type: String, default: '' },
  error: { type: String, default: '' },
})

const text = computed(() =>
  props.busy ? '正在处理，请稍候…' : [props.notice, props.error].filter(Boolean).join(' '),
)
</script>

<template>
  <div v-if="busy || notice || error" role="status" class="notice" :class="{ error: error && !busy }">
    <LoaderCircle v-if="busy" :size="17" class="spin" />
    <CircleAlert v-else-if="error" :size="17" />
    <span class="notice-text">{{ text }}<i v-if="busy" class="skeleton-bar"></i></span>
  </div>
</template>

<style scoped>
.notice {
  animation: rise-in var(--dur-med) ease both;
  display: flex;
  align-items: flex-start;
  gap: 9px;
  margin-bottom: 16px;
  padding: 12px 16px;
  border-radius: var(--fb-radius-card);
  background: var(--fb-blue-soft);
  color: var(--fb-blue-active);
  font-size: 14px;
  line-height: 1.55;
  overflow-wrap: anywhere;
}
.notice.error {
  background: var(--fb-danger-soft);
  color: var(--fb-danger-text);
}
.notice svg {
  margin-top: 2px;
}
.spin {
  animation: spin 0.9s linear infinite;
}
@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}
</style>

<style scoped>
.notice-text {
  display: grid;
  gap: 7px;
  flex: 1;
}
.skeleton-bar {
  display: block;
  height: 6px;
  width: min(280px, 70%);
  border-radius: var(--fb-radius-pill);
  background: linear-gradient(100deg, var(--fb-chip) 40%, var(--fb-blue-soft-hover) 50%, var(--fb-chip) 60%);
  background-size: 200% 100%;
  animation: shimmer 1.4s linear infinite;
}
</style>
