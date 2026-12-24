<script setup>
import { ref } from 'vue'
import { ArrowUp, Paperclip, Square } from '@lucide/vue'

defineProps({
  question: { type: String, default: '' },
  topK: { type: Number, default: 3 },
  minScore: { type: Number, default: 0 },
  busy: Boolean,
  streaming: Boolean,
  mode: { type: String, default: 'chat' }, // chat | search
})
const emit = defineEmits([
  'update:question', 'update:topK', 'update:minScore', 'submit', 'pick', 'stop',
])

const input = ref(null)

function onInput(event) {
  emit('update:question', event.target.value)
  const el = input.value
  if (el) {
    el.style.height = 'auto'
    el.style.height = Math.min(el.scrollHeight, 132) + 'px'
  }
}

function onEnter(event) {
  if (event.isComposing) return
  event.preventDefault()
  emit('submit')
}
</script>

<template>
  <div class="dock">
    <form class="card composer" @submit.prevent="emit('submit')">
      <textarea
        ref="input"
        :value="question"
        maxlength="500"
        rows="2"
        :disabled="busy && !streaming"
        :placeholder="
          mode === 'search'
            ? '输入要检索的关键词或问题…'
            : '向知识库 Agent 提问，例如：什么是回归测试？'
        "
        @input="onInput"
        @keydown.enter.exact="onEnter"
      ></textarea>
      <footer>
        <button type="button" class="chip" :disabled="busy" @click="emit('pick')">
          <Paperclip :size="16" />添加资料
        </button>
        <label class="chip">
          Top-K
          <select
            :value="topK"
            aria-label="Top-K"
            @change="emit('update:topK', Number($event.target.value))"
          >
            <option v-for="i in 10" :key="i" :value="i">{{ i }}</option>
          </select>
        </label>
        <label v-if="mode === 'search'" class="chip slider">
          最低相似度 {{ minScore.toFixed(2) }}
          <input
            type="range"
            min="0"
            max="0.8"
            step="0.05"
            :value="minScore"
            aria-label="最低相似度"
            @input="emit('update:minScore', Number($event.target.value))"
          />
        </label>
        <button
          v-if="streaming"
          type="button"
          class="send stop"
          aria-label="停止生成"
          @click="emit('stop')"
        >
          <Square :size="17" />
        </button>
        <button
          v-else
          class="send"
          :disabled="busy || !question.trim()"
          :aria-label="mode === 'search' ? '检索' : '发送'"
        >
          <ArrowUp :size="20" />
        </button>
      </footer>
    </form>
    <small class="hint">
      {{
        mode === 'search'
          ? '相似度反映文本匹配程度，不代表答案正确率。'
          : 'Agent 会规划检索、阅读证据并流式生成带引用的回答，请结合原文核对。'
      }}
    </small>
  </div>
</template>

<style scoped>
.dock {
  position: sticky;
  bottom: 0;
  margin-top: 16px;
  padding: 12px 0 4px;
  background: linear-gradient(transparent, var(--fb-bg) 18%);
}
.composer {
  padding: 12px;
  transition: box-shadow 0.2s ease, border-color 0.2s ease;
}
.composer:focus-within {
  border-color: rgba(24, 119, 242, 0.45);
  box-shadow: 0 0 0 4px rgba(24, 119, 242, 0.12), 0 18px 40px rgba(16, 24, 40, 0.1);
}
textarea {
  width: 100%;
  padding: 10px 16px;
  border: 0;
  border-radius: 20px;
  background: var(--fb-input-bg);
  line-height: 1.55;
  resize: none;
  outline: none;
  max-height: 132px;
  overflow-y: auto;
  transition: box-shadow var(--dur-fast) ease;
}
textarea::placeholder {
  color: var(--fb-text-placeholder);
}
textarea:focus {
  box-shadow: 0 0 0 2px var(--fb-blue-soft-hover);
}
footer {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 10px;
}
.chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 7px 14px;
  border-radius: var(--fb-radius-pill);
  background: var(--fb-chip);
  font-size: 14px;
  font-weight: 600;
  transition: background var(--dur-fast) ease;
}
button.chip:hover:not(:disabled),
label.chip:hover {
  background: var(--fb-chip-hover);
}
.chip select {
  border: 0;
  background: none;
  font-weight: 600;
  cursor: pointer;
}
.chip.slider input {
  width: 90px;
  accent-color: var(--fb-blue);
}
.send {
  margin-left: auto;
  box-shadow: 0 6px 16px rgba(24, 119, 242, 0.3);
  transition: transform 0.15s ease, background 0.15s ease;
  width: 40px;
  height: 40px;
  border-radius: 50%;
  background: var(--fb-blue);
  color: #fff;
  display: grid;
  place-items: center;
  transition: background var(--dur-fast) ease;
}
.send:hover:not(:disabled) {
  background: var(--fb-blue-hover);
  transform: translateY(-1px) scale(1.04);
}
.send.stop {
  background: var(--fb-danger);
}
.send:disabled {
  background: var(--fb-chip);
  color: var(--fb-text-secondary);
  opacity: 1;
}
.hint {
  text-align: center;
  margin-top: 10px;
}
</style>
