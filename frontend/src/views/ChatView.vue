<script setup>
import AgentWorkspace from '../components/agent/AgentWorkspace.vue'
import { SUGGESTED_QUESTIONS } from '../config/navigation.js'

defineProps({
  messages: { type: Array, default: () => [] },
  streaming: Boolean,
  busy: Boolean,
  docs: { type: Array, default: () => [] },
  selectedIds: { type: Array, default: () => [] },
  question: { type: String, default: '' },
  topK: { type: Number, default: 5 },
  history: { type: Array, default: () => [] },
})
const emit = defineEmits([
  'update:question', 'update:topK', 'submit', 'stop', 'ask', 'pick',
  'load-samples', 'toggle-doc', 'clear-scope', 'clear-history', 'clear-chat',
])
</script>

<template>
  <AgentWorkspace
    :messages="messages"
    :streaming="streaming"
    :busy="busy"
    :docs="docs"
    :selected-ids="selectedIds"
    :question="question"
    :top-k="topK"
    :history="history"
    :suggestions="SUGGESTED_QUESTIONS"
    @update:question="emit('update:question', $event)"
    @update:top-k="emit('update:topK', $event)"
    @submit="emit('submit')"
    @stop="emit('stop')"
    @ask="emit('ask', $event)"
    @pick="emit('pick')"
    @load-samples="emit('load-samples')"
    @toggle-doc="emit('toggle-doc', $event)"
    @clear-scope="emit('clear-scope')"
    @clear-history="emit('clear-history')"
    @clear-chat="emit('clear-chat')"
  />
</template>
