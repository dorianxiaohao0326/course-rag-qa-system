<script setup>
import { computed } from 'vue'
import { BookOpen } from '@lucide/vue'
import EvidenceCard from './EvidenceCard.vue'
import { answerStatusLabel, fallbackReasonLabel, splitCitationSegments } from '../../utils/answer.js'

const props = defineProps({
  result: { type: Object, required: true },
  asked: { type: String, default: '' },
  mode: { type: String, default: 'chat' }, // chat | search
  docCount: { type: Number, default: 0 },
  openedRank: { type: Number, default: null },
})
const emit = defineEmits(['toggle-source', 'open-source'])

const isSearch = computed(() => props.mode === 'search')
const fallback = computed(() => fallbackReasonLabel(props.result.reason))
const segments = computed(() => splitCitationSegments(props.result.answer))

/** 本地摘录：按引用顺序取对应 hit 的原文。 */
const quotes = computed(() =>
  (props.result.citations ?? [])
    .map((citation) => ({
      number: citation.number,
      text: props.result.hits[citation.number - 1]?.text ?? '',
    }))
    .filter((quote) => quote.text),
)
</script>

<template>
  <article class="card panel">
    <div class="eyebrow">{{ isSearch ? '检索词' : '我的问题' }}</div>
    <h2>{{ asked }}</h2>

    <template v-if="!isSearch">
      <div class="answer-head">
        <span class="answer-icon"><BookOpen :size="18" /></span>
        <strong>{{ answerStatusLabel(result) }}</strong>
        <small v-if="result.elapsed_ms != null" class="elapsed">{{ result.elapsed_ms }} ms</small>
      </div>
      <p v-if="fallback" class="fallback">{{ fallback }}，已回退到本地摘录。</p>
      <p v-if="result.status === 'refused'" class="body">{{ result.answer }}</p>
      <p v-if="result.status === 'partial'" class="body">{{ result.answer.split('\n\n')[0] }}</p>

      <div v-if="result.mode_used === 'online'" class="body">
        <template v-for="(segment, i) in segments" :key="i">
          <button
            v-if="segment.type === 'ref'"
            class="ref"
            @click="emit('open-source', segment.number)"
          >
            {{ segment.value }}</button
          ><template v-else>{{ segment.value }}</template>
        </template>
      </div>
      <template v-else>
        <div v-for="quote in quotes" :key="quote.number" class="body quote">
          {{ quote.text }}
          <button class="ref" @click="emit('toggle-source', quote.number)">
            [{{ quote.number }}]
          </button>
        </div>
      </template>
    </template>

    <h3>{{ isSearch ? '检索结果' : '参考来源' }} · {{ result.hits.length }}</h3>
    <p v-if="isSearch && !result.hits.length">
      {{ docCount ? '未找到匹配片段，请调整关键词。' : '请先导入课程资料。' }}
    </p>
    <EvidenceCard
      v-for="hit in result.hits"
      :key="hit.chunk_id"
      :hit="hit"
      :show-score="isSearch"
      :expanded="isSearch || openedRank === hit.rank"
      @toggle="emit('toggle-source', $event)"
    />
  </article>
</template>

<style scoped>
.panel {
  padding: 20px;
  margin-bottom: auto;
}
.eyebrow {
  font-size: 13px;
  font-weight: 700;
  color: var(--fb-text-secondary);
  margin-bottom: 6px;
}
.answer-head {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 20px 0 10px;
}
.answer-icon {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: var(--fb-blue);
  color: #fff;
  display: grid;
  place-items: center;
}
.fallback {
  padding: 10px 14px;
  border-radius: var(--fb-radius-card);
  background: var(--fb-warning-soft);
  color: var(--fb-warning-text);
  font-size: 14px;
  margin-bottom: 10px;
}
.body {
  color: var(--fb-text);
  line-height: 1.8;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
.quote {
  margin: 10px 0;
}
.ref {
  display: inline-block;
  padding: 0 7px;
  border-radius: var(--fb-radius-pill);
  background: var(--fb-blue-soft);
  color: var(--fb-blue);
  font-size: 13px;
  font-weight: 700;
  line-height: 1.7;
  transition: background var(--dur-fast) ease;
}
.ref:hover {
  background: var(--fb-blue-soft-hover);
}
h3 {
  margin: 22px 0 8px;
  padding-top: 16px;
  border-top: 1px solid var(--fb-divider);
}
</style>

<style scoped>
.elapsed {
  margin-left: auto;
}
</style>
