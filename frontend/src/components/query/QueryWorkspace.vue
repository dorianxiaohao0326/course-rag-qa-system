<script setup>
import { ArrowUpRight, BookOpen, Search, Upload } from '@lucide/vue'
import AnswerPanel from './AnswerPanel.vue'
import QuestionComposer from './QuestionComposer.vue'
import ScopePicker from './ScopePicker.vue'
import BooksIllustration from '../illustrations/BooksIllustration.vue'

/**
 * 问答与检索共用的工作区：空状态引导、结果面板、底部输入框。
 * 两种模式只差文案与提交的 task，状态由 useQuery 持有。
 */
defineProps({
  mode: { type: String, default: 'chat' }, // chat | search
  busy: Boolean,
  docCount: { type: Number, default: 0 },
  question: { type: String, default: '' },
  topK: { type: Number, default: 3 },
  asked: { type: String, default: '' },
  result: { type: Object, default: null },
  openedRank: { type: Number, default: null },
  docs: { type: Array, default: () => [] },
  selectedIds: { type: Array, default: () => [] },
  minScore: { type: Number, default: 0 },
  suggestions: { type: Array, default: () => [] },
})
const emit = defineEmits([
  'update:question',
  'update:topK',
  'submit',
  'ask-suggestion',
  'pick',
  'load-samples',
  'toggle-source',
  'open-source',
  'toggle-doc',
  'clear-scope',
  'update:minScore',
])
</script>

<template>
  <div class="workspace">
    <ScopePicker
      :docs="docs"
      :selected="selectedIds"
      :busy="busy"
      @toggle="emit('toggle-doc', $event)"
      @clear="emit('clear-scope')"
    />
    <div v-if="!result" class="card intro">
      <BooksIllustration v-if="mode === 'chat'" />
      <span v-else class="intro-icon"><Search :size="34" /></span>
      <h1>{{ mode === 'search' ? '检索调试' : '今天想复习什么？' }}</h1>
      <p>
        {{
          mode === 'search'
            ? '查看本地召回的原文、排名和相似度分数。'
            : '围绕软件工程课件提问，点击引用即可核对原文。'
        }}
      </p>
      <div v-if="!docCount" class="intro-actions">
        <button class="btn btn-primary" :disabled="busy" @click="emit('pick')">
          <Upload :size="17" />导入课程资料
        </button>
        <button class="btn btn-secondary" :disabled="busy" @click="emit('load-samples')">
          <BookOpen :size="17" />载入示例课件
        </button>
      </div>
      <div v-else-if="suggestions.length" class="suggestions">
        <button
          v-for="suggestion in suggestions"
          :key="suggestion"
          :disabled="busy"
          @click="emit('ask-suggestion', suggestion)"
        >
          {{ suggestion }}<ArrowUpRight :size="16" />
        </button>
      </div>
    </div>

    <AnswerPanel
      v-else
      :result="result"
      :asked="asked"
      :mode="mode"
      :doc-count="docCount"
      :opened-rank="openedRank"
      @toggle-source="emit('toggle-source', $event)"
      @open-source="emit('open-source', $event)"
    />

    <QuestionComposer
      :question="question"
      :top-k="topK"
      :min-score="minScore"
      :busy="busy"
      :mode="mode"
      @update:question="emit('update:question', $event)"
      @update:top-k="emit('update:topK', $event)"
      @update:min-score="emit('update:minScore', $event)"
      @submit="emit('submit')"
      @pick="emit('pick')"
    />
  </div>
</template>

<style scoped>
.workspace {
  display: flex;
  flex-direction: column;
  min-height: calc(100dvh - 56px - 48px);
}
.intro {
  margin: auto 0;
  padding: 52px 36px;
  animation: rise-in var(--dur-med) var(--ease-out) both;
  text-align: center;
}
.intro-icon {
  width: 72px;
  height: 72px;
  margin: 0 auto;
  border-radius: 50%;
  background: var(--fb-blue-soft);
  color: var(--fb-blue);
  display: grid;
  place-items: center;
}
.intro h1 {
  margin-top: 22px;
  font-size: 36px;
  background: var(--fb-gradient);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}
.intro p {
  margin-top: 8px;
}
.intro-actions {
  display: flex;
  justify-content: center;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 26px;
}
.suggestions {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 9px;
  margin-top: 26px;
}
.suggestions button {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 9px 16px;
  border-radius: var(--fb-radius-pill);
  background: var(--fb-chip);
  font-size: 14px;
  font-weight: 600;
  transition: background var(--dur-fast) ease;
}
.suggestions button:hover:not(:disabled) {
  background: var(--fb-blue-soft);
  color: var(--fb-blue-active);
}
@media (max-width: 800px) {
  .intro {
    padding: 28px 18px;
  }
  .intro h1 {
    font-size: 24px;
  }
}
</style>
