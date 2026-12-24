<script setup>
import QueryWorkspace from '../components/query/QueryWorkspace.vue'
import { SUGGESTED_QUESTIONS } from '../config/navigation.js'

defineProps({
  busy: Boolean,
  docCount: { type: Number, default: 0 },
  question: { type: String, default: '' },
  topK: { type: Number, default: 3 },
  asked: { type: String, default: '' },
  result: { type: Object, default: null },
  openedRank: { type: Number, default: null },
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
])
</script>

<template>
  <QueryWorkspace
    mode="chat"
    :busy="busy"
    :doc-count="docCount"
    :question="question"
    :top-k="topK"
    :asked="asked"
    :result="result"
    :opened-rank="openedRank"
    :suggestions="SUGGESTED_QUESTIONS"
    @update:question="emit('update:question', $event)"
    @update:top-k="emit('update:topK', $event)"
    @submit="emit('submit')"
    @ask-suggestion="emit('ask-suggestion', $event)"
    @pick="emit('pick')"
    @load-samples="emit('load-samples')"
    @toggle-source="emit('toggle-source', $event)"
    @open-source="emit('open-source', $event)"
  />
</template>
