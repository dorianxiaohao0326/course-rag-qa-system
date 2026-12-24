<script setup>
import { FileText, Trash2 } from '@lucide/vue'

defineProps({
  doc: { type: Object, required: true },
  busy: Boolean,
})
const emit = defineEmits(['remove'])
</script>

<template>
  <div class="card doc">
    <span class="doc-icon"><FileText :size="20" /></span>
    <span class="doc-meta">
      <strong>{{ doc.filename }}</strong>
      <small>{{ doc.format.toUpperCase() }} · {{ doc.chunk_count }} 个片段</small>
    </span>
    <button
      class="delete"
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
  overflow-wrap: anywhere;
}
.doc-meta strong {
  font-weight: 600;
}
.doc-meta small {
  margin-top: 1px;
}
.delete {
  margin-left: auto;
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
.delete:hover:not(:disabled) {
  background: var(--fb-danger-soft);
  color: var(--fb-danger);
}
</style>
