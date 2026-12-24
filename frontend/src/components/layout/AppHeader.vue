<script setup>
import { ChevronRight, Moon, PanelLeft, Sun } from '@lucide/vue'

defineProps({
  title: { type: String, required: true },
  online: Boolean,
  busy: Boolean,
  theme: { type: String, default: 'light' },
})
const emit = defineEmits(['open-menu', 'open-settings', 'toggle-theme'])
</script>

<template>
  <header class="header">
    <button class="icon-btn mobile" aria-label="打开菜单" @click="emit('open-menu')">
      <PanelLeft :size="20" />
    </button>
    <span class="crumb">软件工程</span>
    <ChevronRight :size="15" class="crumb-sep" />
    <strong>{{ title }}</strong>
    <button
      class="icon-btn theme"
      :aria-label="theme === 'dark' ? '切换到浅色模式' : '切换到深色模式'"
      @click="emit('toggle-theme')"
    >
      <Sun v-if="theme === 'dark'" :size="19" />
      <Moon v-else :size="19" />
    </button>
    <button class="mode" :disabled="busy" @click="emit('open-settings')">
      <i :class="{ online }"></i>{{ online ? '在线模式' : '本地模式' }}
    </button>
  </header>
</template>

<style scoped>
.header {
  position: sticky;
  top: 0;
  z-index: 2;
  height: 56px;
  padding: 0 20px;
  display: flex;
  align-items: center;
  gap: 8px;
  background: var(--fb-glass);
  backdrop-filter: blur(18px) saturate(1.5);
  box-shadow: none;
  border-bottom: 1px solid var(--fb-hairline);
  font-size: 15px;
}
.crumb,
.crumb-sep {
  color: var(--fb-text-secondary);
}
strong {
  font-weight: 600;
}
.icon-btn {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  background: var(--fb-chip);
  display: grid;
  place-items: center;
  transition: background 0.15s ease;
}
.icon-btn:hover {
  background: var(--fb-chip-hover);
}
.mobile {
  display: none;
}
.theme {
  margin-left: auto;
}
.mode {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 7px 14px;
  border-radius: var(--fb-radius-pill);
  background: var(--fb-chip);
  font-size: 14px;
  font-weight: 600;
  transition: background 0.15s ease;
}
.mode:hover:not(:disabled) {
  background: var(--fb-chip-hover);
}
.mode i {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--fb-text-secondary);
}
.mode i.online {
  background: var(--fb-success);
}
@media (max-width: 800px) {
  .header {
    padding: 0 12px;
    font-size: 14px;
  }
  .mobile {
    display: grid;
  }
}
</style>
