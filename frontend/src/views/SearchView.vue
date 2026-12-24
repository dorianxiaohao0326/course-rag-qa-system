<script setup>
import QueryWorkspace from '../components/query/QueryWorkspace.vue'

defineProps({
  busy: Boolean,
  docCount: { type: Number, default: 0 },
  docs: { type: Array, default: () => [] },
  selectedIds: { type: Array, default: () => [] },
  question: { type: String, default: '' },
  topK: { type: Number, default: 3 },
  minScore: { type: Number, default: 0 },
  asked: { type: String, default: '' },
  result: { type: Object, default: null },
  openedRank: { type: Number, default: null },
})
const emit = defineEmits([
  'update:question', 'update:topK', 'update:minScore', 'submit', 'pick',
  'load-samples', 'toggle-source', 'open-source', 'toggle-doc', 'clear-scope',
])
</script>

<template>
  <QueryWorkspace
    mode="search"
    :busy="busy"
    :doc-count="docCount"
    :docs="docs"
    :selected-ids="selectedIds"
    :question="question"
    :top-k="topK"
    :min-score="minScore"
    :asked="asked"
    :result="result"
    :opened-rank="openedRank"
    @update:question="emit('update:question', $event)"
    @update:top-k="emit('update:topK', $event)"
    @update:min-score="emit('update:minScore', $event)"
    @submit="emit('submit')"
    @pick="emit('pick')"
    @load-samples="emit('load-samples')"
    @toggle-source="emit('toggle-source', $event)"
    @open-source="emit('open-source', $event)"
    @toggle-doc="emit('toggle-doc', $event)"
    @clear-scope="emit('clear-scope')"
  />
</template>
