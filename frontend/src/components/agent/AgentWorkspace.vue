<script setup>
import { nextTick, ref, watch } from 'vue'
import { ArrowUpRight, BookOpen, History, Trash2, Upload } from '@lucide/vue'
import AgentMessage from './AgentMessage.vue'
import QuestionComposer from '../query/QuestionComposer.vue'
import ScopePicker from '../query/ScopePicker.vue'
import ContributionGrid from '../illustrations/ContributionGrid.vue'

/**
 * RAG Agent 对话工作区：空状态引导、多轮消息流、资料范围与输入框。
 * 状态由 useAgent 持有，这里只负责展示与转发事件。
 */
const props = defineProps({
  messages: { type: Array, default: () => [] },
  streaming: Boolean,
  busy: Boolean,
  docs: { type: Array, default: () => [] },
  selectedIds: { type: Array, default: () => [] },
  question: { type: String, default: '' },
  topK: { type: Number, default: 5 },
  history: { type: Array, default: () => [] },
  suggestions: { type: Array, default: () => [] },
})
const emit = defineEmits([
  'update:question', 'update:topK', 'submit', 'stop', 'ask', 'pick',
  'load-samples', 'toggle-doc', 'clear-scope', 'clear-history', 'clear-chat',
])

const thread = ref(null)
watch(
  () => props.messages.map((m) => m.content.length + m.steps.length + m.tools.length).join(','),
  async () => {
    const nearBottom =
      window.innerHeight + window.scrollY >= document.body.scrollHeight - 320
    if (!nearBottom && props.messages.length > 1) return
    await nextTick()
    thread.value?.scrollIntoView({ block: 'end', behavior: 'auto' })
  },
)
</script>

<template>
  <div class="workspace">
    <ScopePicker
      :docs="docs"
      :selected="selectedIds"
      :busy="busy || streaming"
      @toggle="emit('toggle-doc', $event)"
      @clear="emit('clear-scope')"
    />

    <div v-if="!messages.length" class="card intro">
      <div class="intro-main">
        <span class="eyebrow">COURSE RAG AGENT →</span>
        <h1>你的课程。<br />问它就行。</h1>
        <p>规划检索、阅读证据、流式生成，每条结论都带引用原文。</p>
      </div>
      <ContributionGrid class="intro-grid" />
      <div v-if="!docs.length" class="intro-actions">
        <button class="btn btn-primary" :disabled="busy" @click="emit('pick')">
          <Upload :size="17" />导入课程资料
        </button>
        <button class="btn btn-secondary" :disabled="busy" @click="emit('load-samples')">
          <BookOpen :size="17" />载入示例课件
        </button>
      </div>
      <div v-else class="suggestions">
        <button
          v-for="suggestion in suggestions"
          :key="suggestion"
          :disabled="busy || streaming"
          @click="emit('ask', suggestion)"
        >
          {{ suggestion }}<ArrowUpRight :size="16" />
        </button>
      </div>
      <div v-if="history.length" class="history">
        <span class="history-label"><History :size="14" />最近提问</span>
        <button
          v-for="item in history.slice(0, 5)"
          :key="item"
          class="history-item"
          :disabled="busy || streaming"
          @click="emit('ask', item)"
        >
          {{ item }}
        </button>
        <button class="history-clear" aria-label="清空最近提问" @click="emit('clear-history')">
          <Trash2 :size="14" />
        </button>
      </div>
    </div>

    <template v-else>
      <div class="thread-head">
        <small>多轮对话 · Agent 会结合上下文理解追问</small>
        <button class="link" :disabled="streaming" @click="emit('clear-chat')">新对话</button>
      </div>
      <AgentMessage
        v-for="message in messages"
        :key="message.id"
        :message="message"
        :busy="busy || streaming"
        @ask-followup="emit('ask', $event)"
      />
      <div ref="thread"></div>
    </template>

    <QuestionComposer
      :question="question"
      :top-k="topK"
      :busy="busy"
      :streaming="streaming"
      mode="chat"
      @update:question="emit('update:question', $event)"
      @update:top-k="emit('update:topK', $event)"
      @submit="emit('submit')"
      @stop="emit('stop')"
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
  padding: 48px 44px;
  text-align: left;
  display: grid;
  grid-template-columns: 1.2fr 0.8fr;
  align-items: center;
  gap: 36px;
  animation: rise-in var(--dur-med) var(--ease-out) backwards;
}
.intro-main .eyebrow {
  display: inline-block;
  margin-bottom: 18px;
  color: var(--fb-text-secondary);
}
.intro-grid {
  justify-self: end;
  transform: rotate(-1.5deg);
}
.intro h1 {
  margin: 0;
  font-size: clamp(42px, 6vw, 64px);
  line-height: 1.04;
}
.intro :deep(svg) {
  animation: float-y 5s ease-in-out infinite;
  
}
.intro p {
  margin-top: 20px;
  font-size: 17px;
  max-width: 420px;
}
.intro-actions {
  grid-column: 1 / -1;
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 30px;
}
.suggestions {
  grid-column: 1 / -1;
  display: flex;
  flex-wrap: wrap;
  gap: 9px;
  margin-top: 30px;
}
.suggestions button {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 9px 16px;
  border-radius: var(--fb-radius-pill);
  background: var(--fb-chip);
  font-size: 14px;
  font-weight: 700;
}
.suggestions button:hover:not(:disabled) {
  background: var(--fb-blue-soft);
  color: var(--fb-blue-active);
}
.history {
  grid-column: 1 / -1;
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 22px;
  padding-top: 18px;
  border-top: 1px solid var(--fb-divider);
}
.history-label {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  color: var(--fb-text-secondary);
  font-size: 13px;
  font-weight: 700;
}
.history-item {
  max-width: 240px;
  padding: 6px 13px;
  border-radius: var(--fb-radius-pill);
  background: var(--fb-input-bg);
  font-size: 13px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.history-item:hover:not(:disabled) {
  background: var(--fb-blue-soft);
}
.history-clear {
  width: 30px;
  height: 30px;
  border-radius: 50%;
  background: var(--fb-chip);
  color: var(--fb-text-secondary);
  display: grid;
  place-items: center;
}
.thread-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}
.link {
  color: var(--fb-blue);
  font-size: 14px;
  font-weight: 700;
  padding: 4px 6px;
}
.link:hover:not(:disabled) {
  text-decoration: underline;
}
@media (max-width: 1100px) {
  .intro {
    grid-template-columns: 1fr;
    padding: 32px 24px;
    gap: 24px;
  }
  .intro-grid {
    justify-self: start;
  }
}
</style>
