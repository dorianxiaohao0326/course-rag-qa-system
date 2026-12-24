<script setup>
import { computed, ref } from 'vue'
import { BookOpen, Check, Copy, Download } from '@lucide/vue'
import AgentSteps from './AgentSteps.vue'
import EvidenceCard from '../query/EvidenceCard.vue'
import { fallbackReasonLabel, splitCitationSegments } from '../../utils/answer.js'
import { formatPosition } from '../../utils/format.js'

const props = defineProps({
  message: { type: Object, required: true },
  busy: Boolean,
})
const emit = defineEmits(['ask-followup'])

const openedRank = ref(null)
const copied = ref(false)
const isUser = computed(() => props.message.role === 'user')
const streaming = computed(() => props.message.status === 'streaming')
const fallback = computed(() => fallbackReasonLabel(props.message.reason))
const segments = computed(() => splitCitationSegments(props.message.content))
const modeLabel = computed(() => {
  if (streaming.value) return '正在生成'
  if (props.message.modeUsed === 'online') return '在线模型'
  if (props.message.status === 'refused') return '证据不足'
  if (props.message.status === 'partial') return '部分回答'
  if (props.message.status === 'stopped') return '已停止'
  return '本地知识库'
})

function toggle(rank) {
  openedRank.value = openedRank.value === rank ? null : rank
}

const copyFailed = ref(false)
async function copyAnswer() {
  try {
    if (navigator.clipboard?.writeText) {
      await navigator.clipboard.writeText(props.message.content)
    } else {
      const area = document.createElement('textarea')
      area.value = props.message.content
      area.style.position = 'fixed'
      area.style.opacity = '0'
      document.body.appendChild(area)
      area.select()
      const ok = document.execCommand('copy')
      area.remove()
      if (!ok) throw new Error('copy failed')
    }
    copied.value = true
    copyFailed.value = false
  } catch {
    copyFailed.value = true
  }
  setTimeout(() => {
    copied.value = false
    copyFailed.value = false
  }, 1800)
}

function exportMarkdown() {
  const sources = props.message.hits
    .map((hit) => `- [${hit.rank}] ${hit.filename} · ${formatPosition(hit.location)}`)
    .join('\n')
  const text = `# 课程问答\n\n${props.message.content}\n\n## 参考来源\n\n${sources}\n`
  const url = URL.createObjectURL(new Blob([text], { type: 'text/markdown' }))
  const link = document.createElement('a')
  link.href = url
  link.download = 'course-qa-answer.md'
  link.click()
  URL.revokeObjectURL(url)
}
</script>

<template>
  <div v-if="isUser" class="user-row">
    <div class="user-bubble">{{ message.content }}</div>
  </div>

  <article v-else class="card assistant">
    <header>
      <span class="avatar"><BookOpen :size="18" /></span>
      <span class="assistant-meta">
        <strong>知页 Agent</strong>
        <small>
          {{ modeLabel }}
          <template v-if="message.elapsedMs != null"> · {{ message.elapsedMs }} ms</template>
          <template v-if="message.verification">
            · 引用覆盖 {{ message.verification.cited }}/{{ message.verification.total }}
          </template>
        </small>
      </span>
      <span v-if="!streaming && message.content" class="actions">
        <button class="action" @click="copyAnswer">
          <Check v-if="copied" :size="15" /><Copy v-else :size="15" />
          {{ copied ? '已复制' : copyFailed ? '复制失败' : '复制' }}
        </button>
        <button class="action" @click="exportMarkdown">
          <Download :size="15" />导出
        </button>
      </span>
    </header>

    <AgentSteps :steps="message.steps" />
    <div v-if="message.tools?.length" class="tools">
      <span v-for="(tool, i) in message.tools" :key="i" class="tool-chip">
        <strong>检索</strong> {{ tool.query }} · {{ tool.count }} 条<template v-if="tool.elapsed_ms > 0"> · {{ tool.elapsed_ms }}ms</template>
      </span>
    </div>
    <p v-if="fallback" class="fallback">{{ fallback }}，已回退到本地摘录。</p>

    <div class="body">
      <template v-for="(segment, i) in segments" :key="i">
        <button
          v-if="segment.type === 'ref'"
          class="ref"
          @click="openedRank = segment.number"
        >
          {{ segment.value }}</button
        ><template v-else>{{ segment.value }}</template>
      </template>
      <span v-if="streaming" class="caret" aria-hidden="true"></span>
    </div>

    <template v-if="message.hits.length">
      <h3>参考来源 · {{ message.hits.length }}</h3>
      <EvidenceCard
        v-for="hit in message.hits"
        :key="hit.chunk_id"
        :hit="hit"
        :expanded="openedRank === hit.rank"
        @toggle="toggle"
      />
    </template>

    <div v-if="message.followups?.length && !streaming" class="followups">
      <button
        v-for="item in message.followups"
        :key="item"
        :disabled="busy"
        @click="emit('ask-followup', item)"
      >
        {{ item }}
      </button>
    </div>
  </article>
</template>

<style scoped>
.user-row {
  display: flex;
  justify-content: flex-end;
  margin-bottom: 14px;
}
.user-row {
  animation: rise-in var(--dur-med) ease both;
}
.user-bubble {
  max-width: 82%;
  padding: 10px 16px;
  border-radius: 18px;
  background: var(--fb-gradient);
  color: #fff;
  
  line-height: 1.6;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
.assistant {
  padding: 22px 24px;
  animation: rise-in var(--dur-med) var(--ease-out) both;
  margin-bottom: 14px;
}
header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 14px;
}
.avatar {
  width: 38px;
  height: 38px;
  border-radius: 50%;
  background: var(--fb-gradient);
  
  color: #fff;
  display: grid;
  place-items: center;
}
.assistant-meta strong {
  font-weight: 700;
}
.actions {
  margin-left: auto;
  display: flex;
  gap: 6px;
}
.action {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 6px 12px;
  border-radius: var(--fb-radius-pill);
  background: var(--fb-chip);
  font-size: 13px;
  font-weight: 700;
}
.action:hover {
  background: var(--fb-chip-hover);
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
  line-height: 1.8;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  min-height: 24px;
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
}
.ref:hover {
  background: var(--fb-blue-soft-hover);
}
.caret {
  display: inline-block;
  width: 8px;
  height: 17px;
  margin-left: 3px;
  vertical-align: text-bottom;
  background: var(--fb-blue);
  animation: blink 0.9s steps(1) infinite;
}
@keyframes blink {
  50% {
    opacity: 0;
  }
}
h3 {
  margin: 20px 0 8px;
  padding-top: 14px;
  border-top: 1px solid var(--fb-divider);
}
.followups {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 14px;
}
.followups button {
  padding: 8px 14px;
  border-radius: var(--fb-radius-pill);
  background: var(--fb-chip);
  font-size: 13px;
  font-weight: 700;
}
.followups button:hover:not(:disabled) {
  background: var(--fb-blue-soft);
  color: var(--fb-blue-active);
}
</style>

<style scoped>
.tools {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin: -6px 0 14px;
}
.tool-chip {
  padding: 4px 10px;
  border-radius: var(--fb-radius-pill);
  background: var(--fb-input-bg);
  border: 1px solid var(--fb-hairline);
  color: var(--fb-text-secondary);
  font-size: 12px;
  font-variant-numeric: tabular-nums;
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  animation: rise-in var(--dur-med) var(--ease-out) both;
}
.tool-chip strong {
  color: var(--fb-blue);
  font-family: ui-monospace, "SF Mono", Menlo, Consolas, monospace;
  font-weight: 700;
}
</style>
