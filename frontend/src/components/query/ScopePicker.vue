<script setup>
import { LibraryBig } from '@lucide/vue'

defineProps({
  docs: { type: Array, default: () => [] },
  selected: { type: Array, default: () => [] },
  busy: Boolean,
})
const emit = defineEmits(['toggle', 'clear'])
</script>

<template>
  <div v-if="docs.length" class="scope">
    <span class="scope-label"><LibraryBig :size="15" />资料范围</span>
    <button
      class="chip"
      :class="{ active: !selected.length }"
      :disabled="busy"
      @click="emit('clear')"
    >
      全部资料
    </button>
    <button
      v-for="doc in docs"
      :key="doc.id"
      class="chip"
      :class="{ active: selected.includes(doc.id) }"
      :disabled="busy"
      :aria-pressed="selected.includes(doc.id)"
      @click="emit('toggle', doc.id)"
    >
      {{ doc.filename }}
    </button>
  </div>
</template>

<style scoped>
.scope {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 14px;
}
.scope-label {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: var(--fb-text-secondary);
  font-size: 13px;
  font-weight: 700;
}
.chip {
  max-width: 220px;
  padding: 6px 13px;
  border-radius: var(--fb-radius-pill);
  background: var(--fb-surface);
  border: 1.5px solid var(--fb-border);
  font-size: 13px;
  font-weight: 700;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  transition:
    background 0.15s ease,
    color 0.15s ease;
}
.chip:hover:not(:disabled) {
  background: var(--fb-blue-soft);
}
.chip.active {
  background: var(--fb-blue);
  color: var(--fb-on-accent);
  box-shadow: 2px 2px 0 var(--fb-border);
}
</style>
