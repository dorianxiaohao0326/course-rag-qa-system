<script setup>
import { onMounted, ref } from 'vue'
import { Eye, Trash2 } from '@lucide/vue'
import { formatCount, formatDate } from '../../utils/format.js'

/**
 * 书架：每份资料是一本书，书脊宽度随字数、高度与颜色由文件名确定性生成。
 * 点击抽出预览，悬停时书脊探出并露出操作。
 */
defineProps({
  docs: { type: Array, default: () => [] },
  busy: Boolean,
})
const emit = defineEmits(['preview', 'remove'])

const PALETTE = [
  { bg: '#111111', fg: '#ffffff' },
  { bg: '#ffffff', fg: '#111111' },
  { bg: '#3a3a3a', fg: '#ffffff' },
  { bg: '#e8e8e8', fg: '#111111' },
  { bg: '#6a6a6a', fg: '#ffffff' },
  { bg: '#f5f5f5', fg: '#111111' },
  { bg: '#222222', fg: '#ffffff' },
  { bg: '#c9c9c9', fg: '#111111' },
]

function hash(text) {
  let h = 0
  for (const ch of text) h = (h * 31 + ch.codePointAt(0)) >>> 0
  return h
}

const traces = ref({})
onMounted(() => {
  try {
    traces.value = JSON.parse(localStorage.getItem('courseqa-traces') || '{}')
  } catch { traces.value = {} }
})

function traceBand(doc) {
  const count = traces.value[doc.id] || 0
  if (!count) return null
  return Math.min(16, 4 + Math.log2(count + 1) * 4)
}

function spine(doc) {
  const h = hash(String(doc.id))
  const color = PALETTE[h % PALETTE.length]
  const width = Math.min(92, Math.max(52, 44 + Math.log10((doc.char_count || 100) + 10) * 14))
  const height = 196 + (h % 5) * 12
  return {
    background: color.bg,
    color: color.fg,
    width: width + 'px',
    height: height + 'px',
  }
}

function title(filename) {
  return filename.replace(/\.[^.]+$/, '')
}

function ext(filename) {
  return (filename.split('.').pop() || '').toUpperCase()
}
</script>

<template>
  <div class="shelf-wrap card">
    <div class="shelf">
      <article
        v-for="doc in docs"
        :key="doc.id"
        class="book"
        :style="spine(doc)"
        :title="doc.filename"
      >
        <button
          class="spine"
          :disabled="busy"
          :aria-label="'预览 ' + doc.filename"
          @click="emit('preview', doc)"
        >
          <span class="spine-ext">{{ ext(doc.filename) }}</span>
          <span class="spine-title">{{ title(doc.filename) }}</span>
          <span
            v-if="traceBand(doc)"
            class="trace-band"
            :style="{ height: traceBand(doc) + 'px' }"
            :title="'被引用 ' + traces[doc.id] + ' 次'"
          ></span>
          <span class="spine-meta">{{ doc.chunk_count }} 片段</span>
        </button>
        <div class="book-actions">
          <button :disabled="busy" aria-label="预览" @click="emit('preview', doc)">
            <Eye :size="15" />
          </button>
          <button class="danger" :disabled="busy" aria-label="删除" @click="emit('remove', doc)">
            <Trash2 :size="15" />
          </button>
        </div>
        <p class="book-caption">
          {{ formatCount(doc.char_count || 0) }} 字 · {{ formatDate(doc.created_at) }}
        </p>
      </article>
      <div v-if="!docs.length" class="shelf-empty">书架还是空的，导入第一份课件吧。</div>
    </div>
    <div class="shelf-board" aria-hidden="true"></div>
  </div>
</template>

<style scoped>
.shelf-wrap {
  padding: 34px 30px 0;
  overflow: hidden;
}
.shelf {
  display: flex;
  align-items: flex-end;
  gap: 4px;
  min-height: 268px;
  overflow-x: auto;
  padding: 34px 4px 0;
  scrollbar-width: thin;
}
.book {
  position: relative;
  flex-shrink: 0;
  border: 1.5px solid var(--ink);
  border-bottom: 0;
  border-radius: 6px 10px 0 0;
  box-shadow:
    inset 5px 0 0 rgba(11, 11, 11, 0.16),
    inset -3px 0 0 rgba(255, 255, 255, 0.25);
  transition: transform var(--dur-med) var(--ease-spring);
}
.book:hover,
.book:focus-within {
  transform: translateY(-16px) rotate(-0.6deg);
}
.spine {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: space-between;
  width: 100%;
  height: 100%;
  padding: 14px 6px 12px;
  color: inherit;
  cursor: pointer;
}
.spine-ext {
  font-family: var(--fb-font-mono);
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.14em;
  border: 1.5px solid currentColor;
  border-radius: 999px;
  padding: 2px 7px;
}
.spine-title {
  writing-mode: vertical-rl;
  font-family: var(--fb-font-display);
  font-size: 17px;
  font-weight: 900;
  letter-spacing: 0.08em;
  max-height: 58%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.spine-meta {
  white-space: nowrap;
  font-family: var(--fb-font-mono);
  font-size: 10px;
  letter-spacing: 0.1em;
  opacity: 0.75;
}
.book-actions {
  position: absolute;
  top: 6px;
  right: 6px;
  display: flex;
  gap: 5px;
  opacity: 0;
  transform: translateY(4px);
  transition:
    opacity var(--dur-fast) var(--ease-out),
    transform var(--dur-fast) var(--ease-out);
}
.book:hover .book-actions,
.book:focus-within .book-actions {
  opacity: 1;
  transform: none;
}
.book-actions button {
  display: grid;
  place-items: center;
  width: 30px;
  height: 30px;
  border: 1.5px solid var(--ink);
  border-radius: 9px;
  background: var(--fb-surface);
  color: var(--ink);
  box-shadow: 2px 2px 0 var(--ink);
  cursor: pointer;
}
.book-actions .danger:hover {
  background: #ffd9d4;
}
.book-caption {
  position: absolute;
  left: 50%;
  bottom: 8px;
  transform: translateX(-50%);
  white-space: nowrap;
  font-family: var(--fb-font-mono);
  font-size: 10px;
  color: var(--fb-text-secondary);
  opacity: 0;
  transition: opacity var(--dur-fast) var(--ease-out);
}
.book:hover .book-caption {
  opacity: 1;
}
.shelf-empty {
  align-self: center;
  margin: auto;
  color: var(--fb-text-secondary);
  font-weight: 700;
}
.shelf-board {
  height: 18px;
  margin: 0 -30px;
  background: var(--ink);
  border-top: 1.5px solid var(--ink);
  box-shadow: 0 -4px 0 rgba(11, 11, 11, 0.12);
}
@media (prefers-reduced-motion: reduce) {
  .book {
    transition: none;
  }
}
</style>

<style scoped>
@media (hover: none) {
  .book-actions {
    opacity: 1;
    transform: none;
  }
  .book-actions button {
    width: 36px;
    height: 36px;
  }
}
.book {
  box-shadow:
    inset 5px 0 0 rgba(11, 11, 11, 0.16),
    inset -3px 0 0 rgba(255, 255, 255, 0.25),
    inset 0 26px 0 -24px rgba(11, 11, 11, 0.35),
    inset 0 -26px 0 -24px rgba(11, 11, 11, 0.35);
}
</style>

<style scoped>
.trace-band {
  width: 70%;
  border-radius: 2px;
  background: linear-gradient(90deg, #c8a24a, #f2d98c, #c8a24a);
  box-shadow: 0 0 6px rgba(242, 217, 140, 0.8);
}
</style>
