<script setup>
import QueryWorkspace from '../components/query/QueryWorkspace.vue'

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
  'pick',
  'load-samples',
  'toggle-source',
  'open-source',
])
</script>

<template>
  <QueryWorkspace
    mode="search"
    :busy="busy"
    :doc-count="docCount"
    :question="question"
    :top-k="topK"
    :asked="asked"
    :result="result"
    :opened-rank="openedRank"
    @update:question="emit('update:question', $event)"
    @update:top-k="emit('update:topK', $event)"
    @submit="emit('submit')"
    @pick="emit('pick')"
    @load-samples="emit('load-samples')"
    @toggle-source="emit('toggle-source', $event)"
    @open-source="emit('open-source', $event)"
  />
</template>
