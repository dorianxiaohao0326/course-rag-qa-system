<script setup>
import DocumentCard from '../components/library/DocumentCard.vue'
import DocumentPreview from '../components/library/DocumentPreview.vue'
import StatsCards from '../components/library/StatsCards.vue'
import UploadDropzone from '../components/library/UploadDropzone.vue'
import UploadQueue from '../components/library/UploadQueue.vue'

defineProps({
  docs: { type: Array, default: () => [] },
  stats: { type: Object, default: null },
  queue: { type: Array, default: () => [] },
  preview: { type: Object, default: null },
  busy: Boolean,
  hasRemainingSamples: Boolean,
})
const emit = defineEmits([
  'pick', 'drop-files', 'load-samples', 'remove', 'preview', 'close-preview', 'preview-page',
])
</script>

<template>
  <div>
    <span class="eyebrow">KNOWLEDGE BASE →</span>
    <h1>知识库</h1>
    <p class="subtitle">导入课程资料后，Agent 即可在问答和检索中引用原文。</p>

    <StatsCards :stats="stats" />

    <UploadDropzone
      :busy="busy"
      @pick="emit('pick')"
      @drop-files="emit('drop-files', $event)"
    />
    <UploadQueue :queue="queue" />

    <div class="row">
      <h3>课程资料 · {{ docs.length }}</h3>
      <button
        v-if="hasRemainingSamples"
        class="link"
        :disabled="busy"
        @click="emit('load-samples')"
      >
        载入示例课件
      </button>
    </div>
    <p v-if="!docs.length" class="empty">还没有资料，可以先用示例课件体验问答。</p>
    <DocumentCard
      v-for="doc in docs"
      :key="doc.id"
      :doc="doc"
      :busy="busy"
      @remove="emit('remove', $event)"
      @preview="emit('preview', $event)"
    />

    <DocumentPreview
      :preview="preview"
      :busy="busy"
      @close="emit('close-preview')"
      @page="emit('preview-page', $event)"
    />
  </div>
</template>

<style scoped>
.subtitle {
  margin: 6px 0 20px;
}
.row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin: 24px 0 12px;
}
.link {
  color: var(--fb-blue);
  font-size: 15px;
  font-weight: 700;
  padding: 4px 6px;
  border-radius: var(--fb-radius-control);
}
.link:hover:not(:disabled) {
  text-decoration: underline;
}
.empty {
  padding: 8px 2px;
}
</style>

<style scoped>
.eyebrow {
  display: inline-block;
  margin-bottom: 10px;
  color: var(--fb-text-secondary);
}
h1 {
  font-size: clamp(36px, 5vw, 52px);
}
</style>
