<script setup>
import { Check, RefreshCw } from '@lucide/vue'

defineProps({
  busy: Boolean,
  url: { type: String, default: '' },
  model: { type: String, default: '' },
  apiKey: { type: String, default: '' },
  online: Boolean,
  models: { type: Array, default: () => [] },
  probe: { type: String, default: '' },
  savedKey: Boolean,
  cfg: { type: Object, default: () => ({}) },
  presets: { type: Array, default: () => [] },
})
const emit = defineEmits([
  'update:url',
  'update:model',
  'update:apiKey',
  'update:online',
  'preset',
  'select-model',
  'check',
  'save',
])
</script>

<template>
  <div>
    <span class="eyebrow">MODEL SETTINGS →</span>
    <h1>模型设置</h1>
    <p class="subtitle">支持 OpenAI 官方接口和兼容 Chat Completions 的中转站。</p>
    <div class="status-card" :class="{ online: cfg.mode === 'online' }">
      <strong>{{ cfg.mode === 'online' ? '在线问答已启用' : '当前为本地模式' }}</strong>
      <span>
        {{ cfg.has_api_key ? '密钥已保存' : '尚未保存密钥' }}
        <template v-if="cfg.model"> · {{ cfg.model }}</template>
        <template v-if="cfg.base_url"> · {{ cfg.base_url }}</template>
      </span>
    </div>
    <ol class="steps">
      <li>填服务地址</li>
      <li>填 API Key</li>
      <li>获取并选择模型</li>
      <li>勾选启用在线问答</li>
      <li>点保存配置</li>
    </ol>

    <form class="card settings" @submit.prevent="emit('save', false)">
      <fieldset :disabled="busy">
        <div class="row">
          <h3>服务配置</h3>
          <div class="actions">
            <button
              v-for="preset in presets"
              :key="preset.url"
              type="button"
              class="btn btn-secondary btn-small"
              @click="emit('preset', preset.url)"
            >
              {{ preset.label }}
            </button>
          </div>
        </div>

        <label class="field">
          服务地址（Base URL）
          <input
            type="url"
            :value="url"
            required
            placeholder="https://api.openai.com/v1"
            @input="emit('update:url', $event.target.value.trim())"
          />
        </label>
        <p class="hint">填写服务商提供的 HTTPS 根地址，保留版本路径，无需添加 /chat/completions。</p>

        <label class="field">
          API Key
          <input
            type="password"
            :value="apiKey"
            autocomplete="off"
            :placeholder="savedKey ? '已配置 · 留空保持不变' : '请输入该服务专用密钥'"
            @input="emit('update:apiKey', $event.target.value.trim())"
          />
        </label>

        <label class="field">
          模型名称
          <input
            :value="model"
            placeholder="输入模型 ID，或从服务获取"
            @input="emit('update:model', $event.target.value.trim())"
          />
        </label>
        <select
          v-if="models.length"
          class="model-list"
          aria-label="选择可用模型"
          :value="models.includes(model) ? model : ''"
          @change="emit('select-model', $event.target.value)"
        >
          <option value="" disabled>选择可用模型（{{ models.length }}）</option>
          <option v-for="id in models" :key="id" :value="id">{{ id }}</option>
        </select>

        <p class="hint">
          下方操作会向上述地址发送密钥，不发送课件。测试会调用一次所填模型，可能产生少量费用。
        </p>
        <div class="actions">
          <button type="button" class="btn btn-secondary" @click="emit('check', true)">
            获取模型列表
          </button>
          <button type="button" class="btn btn-secondary" @click="emit('check', false)">
            测试连接
          </button>
        </div>
        <p v-if="probe" class="probe" role="status">{{ probe }}</p>

        <label class="toggle">
          <input
            type="checkbox"
            :checked="online"
            @change="emit('update:online', $event.target.checked)"
          />
          <span>启用在线问答，同意将问题和相关证据片段发送至上述服务</span>
        </label>
        <p class="hint">保存后生效。取消勾选并保存即可切回本地问答。会话配置仅保存在服务端内存。</p>

        <div class="row footer-row">
          <button class="btn btn-primary" :disabled="busy"><Check :size="17" />保存配置</button>
          <button
            type="button"
            class="btn btn-secondary"
            :disabled="busy"
            @click="emit('save', true)"
          >
            <RefreshCw :size="16" />恢复默认
          </button>
        </div>
      </fieldset>
    </form>
  </div>
</template>

<style scoped>
.subtitle {
  margin: 6px 0 20px;
}
.settings {
  padding: 20px;
}
fieldset {
  border: 0;
  padding: 0;
  margin: 0;
  min-width: 0;
}
.row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}
.actions {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
.btn-small {
  padding: 7px 14px;
  font-size: 14px;
}
.field {
  display: block;
  margin-top: 20px;
  font-size: 15px;
  font-weight: 700;
}
.field input,
.model-list {
  display: block;
  width: 100%;
  margin-top: 8px;
  padding: 12px 14px;
  border: 1px solid var(--fb-border);
  border-radius: var(--fb-radius-control);
  background: var(--fb-form-bg);
  font-weight: 400;
  outline: none;
  transition:
    border-color 0.15s ease,
    box-shadow 0.15s ease;
}
.field input::placeholder {
  color: var(--fb-text-placeholder);
}
.field input:focus,
.model-list:focus {
  border-color: var(--fb-blue);
  box-shadow: 0 0 0 2px var(--fb-blue-soft-hover);
  background: var(--fb-surface);
}
.model-list {
  margin-top: 10px;
  cursor: pointer;
}
.hint {
  margin-top: 8px;
  font-size: 13px;
}
.settings .actions {
  margin-top: 16px;
}
.probe {
  margin-top: 14px;
  padding: 11px 14px;
  border-radius: var(--fb-radius-card);
  background: var(--fb-blue-soft);
  color: var(--fb-blue-active);
  font-size: 14px;
}
.toggle {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-top: 22px;
  line-height: 1.55;
  cursor: pointer;
}
.toggle input {
  appearance: none;
  width: 44px;
  height: 24px;
  margin: 0;
  border-radius: var(--fb-radius-pill);
  background: var(--fb-chip);
  position: relative;
  cursor: pointer;
  flex-shrink: 0;
  transition: background var(--dur-fast) ease;
}
.toggle input::after {
  content: '';
  position: absolute;
  top: 3px;
  left: 3px;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: #fff;
  box-shadow: var(--fb-shadow-card);
  transition: transform 0.15s ease;
}
.toggle input:checked {
  background: var(--fb-blue);
}
.toggle input:checked::after {
  transform: translateX(20px);
}
.footer-row {
  margin-top: 24px;
  padding-top: 18px;
  border-top: 1px solid var(--fb-divider);
}
@media (max-width: 800px) {
  .settings {
    padding: 16px;
  }
}
</style>

<style scoped>
.eyebrow {
  display: inline-block;
  margin-bottom: 10px;
  color: var(--fb-text-secondary);
}
h1 { font-size: clamp(36px, 5vw, 52px); }
.status-card {
  display: grid;
  gap: 4px;
  padding: 16px 20px;
  margin-bottom: 16px;
  border: 1.5px solid var(--ink);
  border-radius: 16px;
  background: var(--fb-surface);
  box-shadow: 4px 4px 0 var(--ink);
}
.status-card.online { background: var(--lime); }
.status-card strong { font-size: 17px; font-weight: 900; }
.status-card span {
  font-family: var(--fb-font-mono);
  font-size: 12px;
  overflow-wrap: anywhere;
}
.steps {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  list-style: none;
  margin: 0 0 20px;
  padding: 0;
  counter-reset: step;
}
.steps li {
  counter-increment: step;
  padding: 6px 13px;
  border: 1.5px solid var(--ink);
  border-radius: var(--fb-radius-pill);
  background: var(--fb-surface);
  font-size: 13px;
  font-weight: 700;
}
.steps li::before {
  content: counter(step) ' ';
  font-family: var(--fb-font-mono);
  color: var(--fb-success);
}
</style>
