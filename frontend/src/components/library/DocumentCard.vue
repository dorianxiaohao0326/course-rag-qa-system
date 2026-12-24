<script setup>
import { Eye, FileText, Trash2 } from '@lucide/vue'
import { formatCount, formatDate } from '../../utils/format.js'

defineProps({
  doc: { type: Object, required: true },
  busy: Boolean,
})
const emit = defineEmits(['remove', 'preview'])
</script>

<template>
  <div class="card doc">
    <span class="doc-icon"><FileText :size="20" /></span>
    <span class="doc-meta">
      <strong>{{ doc.filename }}</strong>
      <small>
        {{ doc.format.toUpperCase() }} · {{ doc.chunk_count }} 个片段 ·
        {{ formatCount(doc.char_count) }} 字 · {{ formatDate(doc.created_at) }}
      </small>
    </span>
    <button
      class="icon-btn"
      :disabled="busy"
      aria-label="预览片段"
      @click="emit('preview', doc)"
    >
      <Eye :size="17" />
    </button>
    <button
      class="icon-btn delete"
      :disabled="busy"
      aria-label="删除"
      @click="emit('remove', doc)"
    >
      <Trash2 :size="17" />
    </button>
  </div>
</template>

<style scoped>
.doc {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 16px;
  margin-bottom: 10px;
}
.doc-icon {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  background: var(--fb-blue-soft);
  color: var(--fb-blue);
  display: grid;
  place-items: center;
}
.doc-meta {
  min-width: 0;
  margin-right: auto;
  overflow-wrap: anywhere;
}
.doc-meta strong {
  font-weight: 700;
}
.doc-meta small {
  margin-top: 1px;
}
.icon-btn {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: var(--fb-chip);
  color: var(--fb-text-secondary);
  display: grid;
  place-items: center;
  transition:
    background 0.15s ease,
    color 0.15s ease;
}
.icon-btn:hover:not(:disabled) {
  background: var(--fb-blue-soft);
  color: var(--fb-blue);
}
.delete:hover:not(:disabled) {
  background: var(--fb-danger-soft);
  color: var(--fb-danger);
}
</style>
