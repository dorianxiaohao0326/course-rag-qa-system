<script setup>
import { computed, defineAsyncComponent, onMounted, ref, watch } from 'vue'
import AppHeader from './components/layout/AppHeader.vue'
import AppSidebar from './components/layout/AppSidebar.vue'
const PaperCanvas = defineAsyncComponent(() => import('./components/layout/PaperCanvas.vue'))
import FilePicker from './components/common/FilePicker.vue'
import NoticeBar from './components/common/NoticeBar.vue'
import ChatView from './views/ChatView.vue'
import LibraryView from './views/LibraryView.vue'
import SearchView from './views/SearchView.vue'
import SettingsView from './views/SettingsView.vue'
import { PAGES } from './config/navigation.js'
import { useAgent } from './composables/useAgent.js'
import { useAsyncTask } from './composables/useAsyncTask.js'
import { useDocuments } from './composables/useDocuments.js'
import { useModelConfig, PROVIDER_PRESETS } from './composables/useModelConfig.js'
import { useQuery } from './composables/useQuery.js'

/**
 * 应用外壳：只负责布局、视图切换与把各 composable 的状态接线到视图。
 * Agent 对话在 useAgent，检索在 useQuery，知识库在 useDocuments，
 * 模型设置在 useModelConfig，异步提示统一由 useAsyncTask 承载。
 */
const task = useAsyncTask()
const { busy, notice, error, clearMessages } = task

const query = useQuery(task)
const {
  question, asked, result, topK, openedRank, documentIds, minScore,
  ask, toggleDocument, clearScope, toggleSource, openSource,
} = query

const agent = useAgent(task)
const { messages, streaming, history } = agent
const agentQuestion = ref('')
const agentScope = ref([])
function toggleAgentScope(id) {
  agentScope.value = agentScope.value.includes(id)
    ? agentScope.value.filter((item) => item !== id)
    : [...agentScope.value, id]
}
const agentTopK = ref(5)

const documents = useDocuments(task, {
  onChanged: () => {
    result.value = null
  },
})
const {
  docs, stats, queue, preview, totalChunks, remainingSamples,
  upload, loadSamples, remove, openPreview, closePreview,
} = documents

const config = useModelConfig(task)
const { cfg, url, model, apiKey, online, models, probe, savedKey } = config

const tab = ref('chat')
const menuOpen = ref(false)
const picker = ref(null)

const activePage = computed(() => PAGES.find((page) => page.id === tab.value))

function navigate(id) {
  tab.value = id
  menuOpen.value = false
  if (id !== 'chat') query.reset()
  clearMessages()
  config.clearKey()
}

function sendAgent(text = agentQuestion.value) {
  const value = text.trim()
  if (!value || streaming.value) return
  agentQuestion.value = ''
  agent.send(value, { topK: agentTopK.value, documentIds: agentScope.value })
}

function previewPage(offset) {
  if (preview.value) openPreview(preview.value.document, Math.max(0, offset))
}

watch(docs, (list) => {
  const alive = new Set(list.map((doc) => doc.id))
  agentScope.value = agentScope.value.filter((id) => alive.has(id))
  documentIds.value = documentIds.value.filter((id) => alive.has(id))
})

onMounted(() =>
  task.run(async () => {
    await documents.refresh()
    await config.load()
  }),
)
</script>

<template>
  <PaperCanvas />
  <FilePicker ref="picker" @select="upload" />
  <div v-if="menuOpen" class="shade" @click="menuOpen = false"></div>

  <AppSidebar
    :class="{ show: menuOpen }"
    :pages="PAGES"
    :active-tab="tab"
    :busy="busy"
    :doc-count="docs.length"
    :total-chunks="totalChunks"
    @navigate="navigate"
  />

  <main>
    <AppHeader
      :title="activePage.label"
      :online="cfg.mode === 'online'"
      :busy="busy"
      @open-menu="menuOpen = true"
      @open-settings="navigate('settings')"
    />
    <section :key="tab" class="view-enter">
      <NoticeBar :busy="busy && !streaming" :notice="notice" :error="error" />

      <ChatView
        v-if="tab === 'chat'"
        :messages="messages"
        :streaming="streaming"
        :busy="busy"
        :docs="docs"
        :selected-ids="agentScope"
        :question="agentQuestion"
        :top-k="agentTopK"
        :history="history"
        @update:question="agentQuestion = $event"
        @update:top-k="agentTopK = $event"
        @submit="sendAgent()"
        @stop="agent.stop"
        @ask="sendAgent"
        @pick="picker.open()"
        @load-samples="loadSamples"
        @toggle-doc="toggleAgentScope"
        @clear-scope="agentScope = []"
        @clear-history="agent.wipeHistory"
        @clear-chat="agent.clear"
      />
      <LibraryView
        v-else-if="tab === 'library'"
        :docs="docs"
        :stats="stats"
        :queue="queue"
        :preview="preview"
        :busy="busy"
        :has-remaining-samples="remainingSamples.length > 0"
        @pick="picker.open()"
        @drop-files="upload"
        @load-samples="loadSamples"
        @remove="remove"
        @preview="openPreview"
        @close-preview="closePreview"
        @preview-page="previewPage"
      />
      <SearchView
        v-else-if="tab === 'search'"
        :busy="busy"
        :doc-count="docs.length"
        :docs="docs"
        :selected-ids="documentIds"
        :question="question"
        :top-k="topK"
        :min-score="minScore"
        :asked="asked"
        :result="result"
        :opened-rank="openedRank"
        @update:question="question = $event"
        @update:top-k="topK = $event"
        @update:min-score="minScore = $event"
        @submit="ask('search')"
        @pick="picker.open()"
        @load-samples="loadSamples"
        @toggle-source="toggleSource"
        @open-source="openSource"
        @toggle-doc="toggleDocument"
        @clear-scope="clearScope"
      />
      <SettingsView
        v-else
        :busy="busy"
        :url="url"
        :model="model"
        :api-key="apiKey"
        :online="online"
        :models="models"
        :probe="probe"
        :saved-key="savedKey"
        :cfg="cfg"
        :presets="PROVIDER_PRESETS"
        @update:url="config.editAddress"
        @update:model="config.editModel"
        @update:api-key="config.editKey"
        @update:online="online = $event"
        @preset="config.editAddress"
        @select-model="config.selectModel"
        @check="config.check"
        @save="config.save"
      />
    </section>
  </main>
</template>

<style scoped>
main {
  margin-left: 272px;
}
section {
  max-width: 920px;
  margin: 0 auto;
  padding: 32px 28px 40px;
}
.shade {
  display: none;
}
@media (max-width: 800px) {
  main {
    margin-left: 0;
  }
  section {
    padding: 16px 12px 24px;
  }
  .shade {
    display: block;
    position: fixed;
    inset: 0;
    background: rgba(0, 0, 0, 0.45);
    z-index: 2;
  }
}
</style>
