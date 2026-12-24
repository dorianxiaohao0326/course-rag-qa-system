<script setup>
import { Check, CircleAlert, Copy, LoaderCircle } from '@lucide/vue'

defineProps({ queue: { type: Array, default: () => [] } })

const LABELS = {
  waiting: '等待导入',
  uploading: '导入中',
  done: '完成',
  duplicate: '重复',
  failed: '失败',
}
</script>

<template>
  <div v-if="queue.length" class="card queue">
    <h3>导入队列</h3>
    <div v-for="(item, i) in queue" :key="i" class="queue-item">
      <LoaderCircle v-if="item.status === 'uploading'" :size="18" class="spin" />
      <Check v-else-if="item.status === 'done'" :size="18" class="ok" />
      <Copy v-else-if="item.status === 'duplicate'" :size="18" class="dup" />
      <CircleAlert v-else-if="item.status === 'failed'" :size="18" class="bad" />
      <span v-else class="dot"></span>
      <span class="queue-meta">
        <strong>{{ item.name }}</strong>
        <small>{{ LABELS[item.status] }}{{ item.message ? ' · ' + item.message : '' }}</small>
      </span>
    </div>
  </div>
</template>

<style scoped>
.queue {
  padding: 16px 20px;
  margin-top: 16px;
}
.queue h3 {
  margin-bottom: 8px;
}
.queue-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px 0;
  border-top: 1px solid var(--fb-divider);
}
.queue-item:first-of-type {
  border-top: 0;
}
.queue-meta {
  min-width: 0;
  overflow-wrap: anywhere;
}
.queue-meta strong {
  font-weight: 700;
  font-size: 14px;
}
.ok {
  color: var(--fb-success);
}
.dup {
  color: var(--fb-blue);
}
.bad {
  color: var(--fb-danger);
}
.dot {
  width: 10px;
  height: 10px;
  margin: 4px;
  border-radius: 50%;
  background: var(--fb-chip-hover);
}
.spin {
  color: var(--fb-blue);
  animation: spin 0.9s linear infinite;
}
@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}
</style>
