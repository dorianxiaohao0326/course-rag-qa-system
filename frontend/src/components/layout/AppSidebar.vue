<script setup>
import { BookOpen, ChevronRight, Layers, Plus, ShieldCheck } from '@lucide/vue'

defineProps({
  pages: { type: Array, required: true },
  activeTab: { type: String, required: true },
  busy: Boolean,
  docCount: { type: Number, default: 0 },
  totalChunks: { type: Number, default: 0 },
})
const emit = defineEmits(['navigate'])
</script>

<template>
  <aside class="sidebar">
    <div class="logo">
      <span class="logo-mark"><BookOpen :size="22" /></span>
      <span class="logo-text">知页</span>
      <small>CourseQA</small>
    </div>

    <button class="btn btn-primary new-chat" :disabled="busy" @click="emit('navigate', 'chat')">
      <Plus :size="19" />新建问答
    </button>

    <nav>
      <button
        v-for="page in pages"
        :key="page.id"
        class="nav-item"
        :class="{ active: activeTab === page.id }"
        :disabled="busy"
        @click="emit('navigate', page.id)"
      >
        <span class="nav-icon"><component :is="page.icon" :size="19" /></span>
        {{ page.label }}
        <span v-if="page.id === 'library'" class="nav-badge">{{ docCount }}</span>
      </button>
    </nav>

    <div class="sidebar-end">
      <button class="card course" :disabled="busy" @click="emit('navigate', 'library')">
        <span class="course-icon"><Layers :size="19" /></span>
        <span class="course-text">
          软件工程
          <small>{{ docCount }} 份资料 · {{ totalChunks }} 个片段</small>
        </span>
        <ChevronRight :size="16" class="course-arrow" />
      </button>
      <small class="privacy"><ShieldCheck :size="15" />课程资料保存在本机</small>
    </div>
  </aside>
</template>

<style scoped>
.sidebar {
  position: fixed;
  inset: 0 auto 0 0;
  width: 300px;
  padding: 16px 12px;
  display: flex;
  flex-direction: column;
  z-index: 3;
  overflow-y: auto;
  background: color-mix(in srgb, var(--fb-bg) 55%, transparent);
  backdrop-filter: blur(18px) saturate(1.4);
  border-right: 1px solid var(--fb-hairline);
}
.logo {
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 4px 8px;
}
.logo-mark {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  background: var(--fb-gradient);
  color: #fff;
  display: grid;
  place-items: center;
  box-shadow: 0 8px 20px rgba(24, 119, 242, 0.32);
}
.logo-text {
  font-family: var(--fb-font-display);
  font-size: 27px;
  font-weight: 600;
  background: var(--fb-gradient);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  letter-spacing: 0.14em;
}
.logo small {
  font-size: 13px;
  font-weight: 600;
}
.new-chat {
  margin: 20px 4px 16px;
  padding: 11px 16px;
}
nav {
  display: grid;
  gap: 2px;
}
.nav-item {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
  padding: 9px 8px;
  border-radius: var(--fb-radius-card);
  font-size: 15px;
  text-align: left;
  transition: background 0.15s ease;
}
.nav-item:hover:not(:disabled) {
  background: var(--fb-chip);
}
.nav-item {
  position: relative;
}
.nav-item.active {
  background: var(--fb-surface);
  box-shadow: var(--fb-shadow-card);
  font-weight: 600;
}
.nav-item.active::before {
  content: '';
  position: absolute;
  left: -12px;
  top: 20%;
  height: 60%;
  width: 3px;
  border-radius: var(--fb-radius-pill);
  background: var(--fb-gradient);
}
.nav-icon {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: var(--fb-blue-soft);
  color: var(--fb-blue);
  display: grid;
  place-items: center;
}
.nav-item.active .nav-icon {
  background: var(--fb-gradient);
  color: #fff;
}
.nav-badge {
  margin-left: auto;
  min-width: 22px;
  padding: 1px 7px;
  border-radius: var(--fb-radius-pill);
  background: var(--fb-chip);
  color: var(--fb-text-secondary);
  font-size: 12px;
  font-weight: 600;
  text-align: center;
}
.sidebar-end {
  margin-top: auto;
  padding-top: 32px;
}
.course {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
  padding: 12px;
  text-align: left;
  font-weight: 600;
  transition: background 0.15s ease;
}
.course:hover:not(:disabled) {
  background: var(--fb-surface-hover);
}
.course-icon {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: var(--fb-blue-soft);
  color: var(--fb-blue);
  display: grid;
  place-items: center;
}
.course-text small {
  margin-top: 2px;
}
.course-arrow {
  margin-left: auto;
  color: var(--fb-text-secondary);
}
.privacy {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  margin-top: 16px;
}
@media (max-width: 800px) {
  .sidebar {
    display: none;
    width: 280px;
    box-shadow: var(--fb-shadow-pop);
  }
  .sidebar.show {
    display: flex;
  }
}
</style>
