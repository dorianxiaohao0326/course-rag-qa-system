<script setup>
import { computed, onBeforeUnmount, onMounted } from 'vue'
import { ChevronLeft, ChevronRight, X } from '@lucide/vue'
import { formatCount, formatDate, formatPosition } from '../../utils/format.js'

const props = defineProps({
  preview: { type: Object, default: null },
  busy: Boolean,
})
const emit = defineEmits(['close', 'page'])

const hasPrev = computed(() => props.preview && props.preview.offset > 0)
const hasNext = computed(
  () => props.preview && props.preview.offset + props.preview.chunks.length < props.preview.total,
)

function onKey(event) {
  if (event.key === 'Escape') emit('close')
}
onMounted(() => window.addEventListener('keydown', onKey))
onBeforeUnmount(() => window.removeEventListener('keydown', onKey))
</script>

<template>
  <div v-if="preview" class="shade" @click.self="emit('close')">
    <div class="card dialog" role="dialog" aria-modal="true" :aria-label="preview.document.filename">
      <header>
        <span class="dialog-meta">
          <strong>{{ preview.document.filename }}</strong>
          <small>
            {{ preview.document.format.toUpperCase() }} ·
            {{ preview.document.chunk_count }} 个片段 ·
            {{ formatCount(preview.document.char_count) }} 字 ·
            {{ formatDate(preview.document.created_at) }}导入
          </small>
        </span>
        <button class="icon-btn" aria-label="关闭预览" @click="emit('close')">
          <X :size="19" />
        </button>
      </header>

      <div class="chunks">
        <article v-for="chunk in preview.chunks" :key="chunk.chunk_id" class="chunk">
          <small>片段 {{ chunk.ordinal }} · {{ formatPosition(chunk.location) }}</small>
          <p>{{ chunk.text }}</p>
        </article>
      </div>

      <footer>
        <button
          class="btn btn-secondary"
          :disabled="busy || !hasPrev"
          @click="emit('page', preview.offset - preview.limit)"
        >
          <ChevronLeft :size="16" />上一页
        </button>
        <small>
          {{ preview.offset + 1 }}–{{ preview.offset + preview.chunks.length }}
          / {{ preview.total }}
        </small>
        <button
          class="btn btn-secondary"
          :disabled="busy || !hasNext"
          @click="emit('page', preview.offset + preview.limit)"
        >
          下一页<ChevronRight :size="16" />
        </button>
      </footer>
    </div>
  </div>
</template>

<style scoped>
.shade {
  animation: fade-in var(--dur-med) ease both;
  backdrop-filter: blur(6px);
  position: fixed;
  inset: 0;
  z-index: 10;
  background: rgba(0, 0, 0, 0.55);
  display: grid;
  place-items: center;
  padding: 18px;
}
.dialog {
  animation: pop-in var(--dur-med) var(--ease-out) both;
  width: min(680px, 100%);
  max-height: min(82dvh, 860px);
  display: flex;
  flex-direction: column;
  box-shadow: var(--fb-shadow-pop);
}
header {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 18px 20px 14px;
  border-bottom: 1px solid var(--fb-divider);
}
.dialog-meta {
  min-width: 0;
  overflow-wrap: anywhere;
}
.dialog-meta strong {
  font-size: 18px;
  font-weight: 700;
}
.dialog-meta small {
  margin-top: 3px;
}
.icon-btn {
  margin-left: auto;
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: var(--fb-chip);
  display: grid;
  place-items: center;
}
.icon-btn:hover {
  background: var(--fb-chip-hover);
}
.chunks {
  overflow-y: auto;
  padding: 8px 20px;
}
.chunk {
  padding: 12px 0;
  border-bottom: 1px solid var(--fb-divider);
}
.chunk:last-child {
  border-bottom: 0;
}
.chunk p {
  margin-top: 5px;
  color: var(--fb-text);
  line-height: 1.75;
  white-space: pre-wrap;
}
footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 14px 20px;
  border-top: 1px solid var(--fb-divider);
}
</style>
