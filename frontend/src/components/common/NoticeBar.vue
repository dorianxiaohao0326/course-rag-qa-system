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
    <span>{{ text }}</span>
  </div>
</template>

<style scoped>
.notice {
  animation: rise-in 0.3s ease both;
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
