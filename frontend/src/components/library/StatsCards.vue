<script setup>
import { computed } from 'vue'
import { BookOpen, FileStack, LibraryBig, Type } from '@lucide/vue'
import { formatCount } from '../../utils/format.js'
import { useAnimatedNumber } from '../../composables/useAnimatedNumber.js'

const props = defineProps({ stats: { type: Object, default: null } })
const docCount = useAnimatedNumber(() => props.stats?.document_count ?? 0)
const chunkCount = useAnimatedNumber(() => props.stats?.chunk_count ?? 0)
const totalChars = useAnimatedNumber(() => props.stats?.total_chars ?? 0)

const cards = computed(() => {
  const s = props.stats
  if (!s) return []
  const formats = Object.entries(s.formats ?? {})
    .map(([format, count]) => `${format.toUpperCase()} ${count}`)
    .join(' · ')
  return [
    { icon: LibraryBig, label: '课程资料', value: formatCount(docCount.value), hint: formats || '暂无资料' },
    { icon: FileStack, label: '知识片段', value: formatCount(chunkCount.value), hint: '检索与引用的最小单位' },
    { icon: Type, label: '正文总字数', value: formatCount(totalChars.value), hint: '已提取并入库的文本' },
    { icon: BookOpen, label: '语料版本', value: 'v' + s.revision, hint: '每次导入或删除后递增' },
  ]
})
</script>

<template>
  <div v-if="cards.length" class="stats">
    <div v-for="card in cards" :key="card.label" class="card stat">
      <span class="stat-icon"><component :is="card.icon" :size="20" /></span>
      <span class="stat-body">
        <strong>{{ card.value }}</strong>
        <small>{{ card.label }} · {{ card.hint }}</small>
      </span>
    </div>
  </div>
</template>

<style scoped>
.stats {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 10px;
  margin-bottom: 16px;
}
.stat {
  display: flex;
  animation: rise-in var(--dur-med) ease both;
  align-items: center;
  gap: 12px;
  padding: 14px 16px;
}
.stat-icon {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  background: var(--fb-blue-soft);
  color: var(--fb-blue);
  display: grid;
  place-items: center;
}
.stat:hover {
  transform: translateY(-2px);
  box-shadow: var(--fb-shadow-pop);
}
.stat-body strong {
  font-family: var(--fb-font-display);
  font-size: 24px;
  font-weight: 700;
  line-height: 1.2;
}
.stat-body small {
  margin-top: 2px;
}
</style>
