<script setup>
/** GitHub 贡献图母题：确定性四阶绿格子，作海报装饰。 */
const LEVELS = [
  0, 1, 2, 0, 3, 1, 0, 2, 3, 1, 0, 0, 2, 1,
  1, 3, 0, 2, 1, 0, 2, 0, 1, 3, 2, 0, 1, 0,
  2, 0, 1, 3, 2, 1, 0, 3, 0, 2, 1, 1, 0, 3,
  0, 2, 3, 1, 0, 2, 1, 0, 2, 0, 3, 1, 2, 0,
  3, 1, 0, 2, 3, 0, 1, 2, 0, 1, 0, 3, 1, 2,
  1, 0, 2, 1, 0, 3, 2, 1, 3, 0, 2, 0, 0, 1,
  0, 3, 1, 0, 2, 1, 3, 0, 1, 2, 0, 1, 3, 2,
]
</script>

<template>
  <div class="grid" aria-hidden="true">
    <i v-for="(level, i) in LEVELS" :key="i" :class="'l' + level"></i>
  </div>
</template>

<style scoped>
.grid {
  display: grid;
  grid-template-columns: repeat(14, 1fr);
  gap: 5px;
  width: min(340px, 100%);
}
i {
  aspect-ratio: 1;
  border-radius: 4px;
  background: var(--contrib-0);
}
.l1 { background: var(--contrib-1); }
.l2 { background: var(--contrib-2); }
.l3 { background: var(--contrib-3); }
</style>
