import { computed, ref } from 'vue'
import { fetchModels, getConfig, patchConfig, testConnection } from '../api/courseApi.js'

/** 服务商预设：一键填入 Base URL，密钥仍需用户自己输入。 */
export const PROVIDER_PRESETS = [
  { label: '宁波大学', url: 'https://token.nbu.edu.cn/v1' },
  { label: '使用 OpenAI 官方地址', url: 'https://api.openai.com/v1' },
]

/**
 * 模型设置状态：已保存配置（cfg）与编辑草稿（url / model / key / online）分离。
 * 改地址即清空密钥与探测结果，避免把旧地址的密钥发给新服务。
 */
export function useModelConfig(task) {
  const cfg = ref({})
  const url = ref('')
  const model = ref('')
  const apiKey = ref('')
  const online = ref(false)
  const models = ref([])
  const probe = ref('')

  const savedKey = computed(
    () => cfg.value.has_api_key && url.value.replace(/\/+$/, '') === cfg.value.base_url,
  )

  function applyConfig(data) {
    cfg.value = data
    url.value = data.base_url
    model.value = data.model || ''
    online.value = data.mode === 'online'
    apiKey.value = ''
    models.value = []
    probe.value = ''
  }

  async function load() {
    applyConfig(await getConfig())
  }

  function editAddress(value) {
    url.value = value
    apiKey.value = ''
    models.value = []
    probe.value = ''
  }

  function editModel(value) {
    model.value = value
    probe.value = ''
  }

  function editKey(value) {
    apiKey.value = value
    models.value = []
    probe.value = ''
  }

  function selectModel(value) {
    model.value = value
    probe.value = ''
  }

  function clearKey() {
    apiKey.value = ''
  }

  function draft() {
    const data = { base_url: url.value, model: model.value || null }
    if (apiKey.value) data.api_key = apiKey.value
    return data
  }

  /** list=true 获取模型列表，false 做一次连接测试；都不保存配置。 */
  function check(list) {
    task.run(async () => {
      probe.value = ''
      if (list) models.value = []
      const data = list ? await fetchModels(draft()) : await testConnection(draft())
      if (list) {
        models.value = data.models
        probe.value = data.models.length
          ? '获取到 ' + data.models.length + ' 个模型，请选择支持聊天的模型。'
          : '没有可用列表，请手动输入模型名称。'
      } else {
        probe.value = '连接成功 · ' + data.model + ' · ' + data.latency_ms + ' ms'
      }
    })
  }

  function save(reset = false) {
    task.run(async () => {
      const patch = reset
        ? { model: null, base_url: null, api_key: null, mode: 'local' }
        : { ...draft(), mode: online.value ? 'online' : 'local', consent: online.value }
      applyConfig(await patchConfig(patch))
      task.notice.value = reset
        ? '已恢复后端默认配置'
        : online.value
          ? '已启用在线问答 · ' + model.value
          : '已保存配置，当前为本地模式'
    })
  }

  return {
    cfg,
    url,
    model,
    apiKey,
    online,
    models,
    probe,
    savedKey,
    load,
    editAddress,
    editModel,
    editKey,
    selectModel,
    clearKey,
    check,
    save,
  }
}
