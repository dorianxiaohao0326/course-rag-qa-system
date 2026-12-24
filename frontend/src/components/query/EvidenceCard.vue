<script setup>
import { ChevronRight } from '@lucide/vue'
import { formatPosition } from '../../utils/format.js'
import { splitHighlight } from '../../utils/highlight.js'

defineProps({
  hit: { type: Object, required: true },
  expanded: Boolean,
  showScore: Boolean,
})
const emit = defineEmits(['toggle'])
</script>

<template>
  <div class="evidence">
    <button class="evidence-head" :aria-expanded="expanded" @click="emit('toggle', hit.rank)">
      <span class="rank">{{ hit.rank }}</span>
      <span class="evidence-meta">
        <strong>{{ hit.filename }}</strong>
        <small>{{ formatPosition(hit.location) }} · 片段 {{ hit.ordinal }}</small>
        <span v-if="hit.signals?.length" class="signals">
          <i v-for="signal in hit.signals" :key="signal">{{ signal }}</i>
        </span>
      </span>
      <span class="score-wrap">
        <span class="score">相似度 {{ hit.score.toFixed(3) }}</span>
        <span class="score-bar"><i :style="{ width: Math.round(hit.score * 100) + '%' }"></i></span>
      </span>
      <ChevronRight :size="17" class="chevron" :class="{ open: expanded }" />
    </button>
    <div class="source-wrap" :class="{ open: expanded }"><div class="source"><template v-for="(seg, i) in splitHighlight(hit.text, hit.matched_terms)" :key="i"><mark v-if="seg.hit">{{ seg.text }}</mark><span v-else>{{ seg.text }}</span></template></div></div>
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
  transition: background var(--dur-fast) ease;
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
  font-weight: 700;
}
.evidence-meta small {
  margin-top: 1px;
}
.score-wrap {
  margin-left: auto;
  display: grid;
  gap: 5px;
  justify-items: end;
}
.score-bar {
  width: 76px;
  height: 5px;
  border-radius: var(--fb-radius-pill);
  background: var(--fb-chip);
  overflow: hidden;
}
.score-bar i {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: var(--fb-blue);
}
.score {
  padding: 3px 10px;
  border-radius: var(--fb-radius-pill);
  background: var(--fb-blue-soft);
  color: var(--fb-blue-active);
  font-size: 13px;
  font-weight: 700;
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

<style scoped>
.source mark {
  background: var(--fb-mark);
  color: inherit;
  border-radius: 3px;
  padding: 0 1px;
}
</style>

<style scoped>
.source-wrap {
  display: grid;
  grid-template-rows: 0fr;
  visibility: hidden;
  transition:
    grid-template-rows var(--dur-med) var(--ease-out),
    visibility 0s linear var(--dur-med);
}
.source-wrap.open {
  grid-template-rows: 1fr;
  visibility: visible;
  transition: grid-template-rows var(--dur-med) var(--ease-out);
}
.source-wrap .source {
  overflow: hidden;
  min-height: 0;
}
</style>

<style scoped>
.signals {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  margin-top: 5px;
}
.signals i {
  font-style: normal;
  font-size: 11px;
  font-weight: 700;
  padding: 1px 8px;
  border-radius: var(--fb-radius-pill);
  background: var(--fb-gradient-soft);
  color: var(--fb-blue-active);
}
</style>
