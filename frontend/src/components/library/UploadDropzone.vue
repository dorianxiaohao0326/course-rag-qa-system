<script setup>
import { ref } from 'vue'
import { Upload } from '@lucide/vue'

defineProps({ busy: Boolean })
const emit = defineEmits(['pick', 'drop-files'])

const dragging = ref(false)

function onDrop(event) {
  dragging.value = false
  emit('drop-files', event.dataTransfer.files)
}
</script>

<template>
  <button
    class="dropzone"
    :class="{ dragging }"
    :disabled="busy"
    @click="emit('pick')"
    @dragover.prevent="dragging = true"
    @dragleave="dragging = false"
    @drop.prevent="onDrop"
  >
    <span class="drop-icon"><Upload :size="26" /></span>
    <strong>点击或拖放文件到这里</strong>
    <small>PDF、PPTX、DOCX、MD、TXT · 单文件不超过 20 MB</small>
  </button>
</template>

<style scoped>
.dropzone {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  width: 100%;
  padding: 34px 16px;
  border: 2px dashed var(--fb-divider);
  border-radius: var(--fb-radius-card);
  background: var(--fb-surface);
  box-shadow: var(--fb-shadow-card);
  transition:
    border-color 0.15s ease,
    background 0.15s ease;
}
.dropzone:hover:not(:disabled),
.dropzone.dragging {
  border-color: var(--fb-blue);
  background: var(--fb-blue-soft);
}
.drop-icon {
  width: 56px;
  height: 56px;
  border-radius: 50%;
  background: var(--fb-blue-soft);
  color: var(--fb-blue);
  display: grid;
  place-items: center;
}
.dropzone:hover:not(:disabled) .drop-icon,
.dropzone.dragging .drop-icon {
  background: var(--fb-surface);
}
</style>
