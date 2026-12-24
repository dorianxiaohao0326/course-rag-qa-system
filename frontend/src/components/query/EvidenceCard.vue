<script setup>
import { ChevronRight } from '@lucide/vue'
import { formatPosition } from '../../utils/format.js'

defineProps({
  hit: { type: Object, required: true },
  expanded: Boolean,
  showScore: Boolean,
})
const emit = defineEmits(['toggle'])
</script>

<template>
  <div class="evidence">
    <button class="evidence-head" @click="emit('toggle', hit.rank)">
      <span class="rank">{{ hit.rank }}</span>
      <span class="evidence-meta">
        <strong>{{ hit.filename }}</strong>
        <small>{{ formatPosition(hit.location) }} · 片段 {{ hit.ordinal }}</small>
      </span>
      <span v-if="showScore" class="score">相似度 {{ hit.score.toFixed(3) }}</span>
      <ChevronRight v-else :size="17" class="chevron" :class="{ open: expanded }" />
    </button>
    <div v-if="expanded" class="source">{{ hit.text }}</div>
  </div>
</template>

<style scoped>
.evidence {
  margin-bottom: 10px;
}
.evidence-head {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
  padding: 10px 12px;
  border-radius: var(--fb-radius-card);
  text-align: left;
  font-size: 15px;
  transition: background 0.15s ease;
}
.evidence-head:hover {
  background: var(--fb-surface-hover);
}
.rank {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: var(--fb-blue-soft);
  color: var(--fb-blue);
  display: grid;
  place-items: center;
  font-weight: 700;
  flex-shrink: 0;
}
.evidence-meta {
  min-width: 0;
  overflow-wrap: anywhere;
}
.evidence-meta strong {
  font-weight: 600;
}
.evidence-meta small {
  margin-top: 1px;
}
.score {
  margin-left: auto;
  padding: 3px 10px;
  border-radius: var(--fb-radius-pill);
  background: var(--fb-blue-soft);
  color: var(--fb-blue-active);
  font-size: 13px;
  font-weight: 600;
  white-space: nowrap;
}
.chevron {
  margin-left: auto;
  color: var(--fb-text-secondary);
  transition: transform 0.15s ease;
}
.chevron.open {
  transform: rotate(90deg);
}
.source {
  margin: 2px 12px 8px 60px;
  padding: 10px 14px;
  border-radius: 18px;
  background: var(--fb-input-bg);
  font-size: 15px;
  line-height: 1.7;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
@media (max-width: 800px) {
  .source {
    margin-left: 12px;
  }
}
</style>
