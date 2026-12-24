<script setup>
import { Check, LoaderCircle } from '@lucide/vue'

defineProps({ steps: { type: Array, default: () => [] } })
</script>

<template>
  <ol v-if="steps.length" class="steps">
    <li v-for="step in steps" :key="step.id" :class="step.status">
      <span class="step-icon">
        <LoaderCircle v-if="step.status === 'running'" :size="14" class="spin" />
        <Check v-else :size="14" />
      </span>
      <span class="step-body">
        <strong>{{ step.label }}</strong>
        <small v-if="step.detail">{{ step.detail }}</small>
      </span>
    </li>
  </ol>
</template>

<style scoped>
.steps {
  position: relative;
  list-style: none;
  margin: 0 0 14px;
  padding: 12px 14px;
  border-radius: var(--fb-radius-card);
  background: var(--fb-gradient-soft);
  display: grid;
  gap: 9px;
}
li {
  position: relative;
  display: flex;
  gap: 10px;
  align-items: flex-start;
  animation: rise-in var(--dur-med) var(--ease-out) both;
}
li:not(:last-child)::before {
  content: '';
  position: absolute;
  left: 10px;
  top: 26px;
  bottom: -9px;
  width: 2px;
  border-radius: var(--fb-radius-pill);
  background: color-mix(in srgb, var(--fb-blue) 28%, transparent);
}
.step-icon {
  position: relative;
  z-index: 1;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: var(--fb-blue-soft);
  color: var(--fb-blue);
  display: grid;
  place-items: center;
  flex-shrink: 0;
}
li.running .step-icon {
  position: relative;
  z-index: 1;
  background: var(--fb-blue);
  color: #fff;
}
.step-body strong {
  font-size: 13px;
  font-weight: 600;
}
.step-body small {
  margin-top: 1px;
  overflow-wrap: anywhere;
}
.spin {
  animation: spin 0.9s linear infinite;
}
@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}
</style>
