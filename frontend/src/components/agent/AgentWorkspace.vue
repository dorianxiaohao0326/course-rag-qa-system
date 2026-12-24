<script setup>
import { nextTick, ref, watch } from 'vue'
import { ArrowUpRight, BookOpen, History, Trash2, Upload } from '@lucide/vue'
import AgentMessage from './AgentMessage.vue'
import QuestionComposer from '../query/QuestionComposer.vue'
import ScopePicker from '../query/ScopePicker.vue'
import BooksIllustration from '../illustrations/BooksIllustration.vue'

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
  () => props.messages.map((m) => m.content).join('').length,
  async () => {
    await nextTick()
    thread.value?.scrollIntoView({ block: 'end', behavior: 'smooth' })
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
      <BooksIllustration />
      <h1>今天想复习什么？</h1>
      <p>我是课程知识库 Agent，会规划检索、阅读证据，再流式生成带引用的回答。</p>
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
  padding: 52px 36px;
  animation: rise-in 0.45s cubic-bezier(0.22, 0.9, 0.3, 1) both;
  text-align: center;
}
.intro h1 {
  margin-top: 22px;
  font-size: 36px;
  background: var(--fb-gradient);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}
.intro :deep(svg) {
  animation: float-y 5s ease-in-out infinite;
  filter: drop-shadow(0 14px 22px rgba(24, 119, 242, 0.16));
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
}
.suggestions button:hover:not(:disabled) {
  background: var(--fb-blue-soft);
  color: var(--fb-blue-active);
}
.history {
  display: flex;
  align-items: center;
  justify-content: center;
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
  font-weight: 600;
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
  font-weight: 600;
  padding: 4px 6px;
}
.link:hover:not(:disabled) {
  text-decoration: underline;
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
