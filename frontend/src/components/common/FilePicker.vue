<script setup>
import { ref } from 'vue'

/** 隐藏的文件选择器：父组件通过 ref 调用 open()，选中后 emit('select', files)。 */
const emit = defineEmits(['select'])
const input = ref(null)

function open() {
  input.value?.click()
}

function onChange(event) {
  const files = event.target.files
  event.target.value = ''
  if (files?.length) emit('select', files)
}

defineExpose({ open })
</script>

<template>
  <input
    ref="input"
    hidden
    type="file"
    multiple
    accept=".pdf,.docx,.pptx,.txt,.md"
    @change="onChange"
  />
</template>
