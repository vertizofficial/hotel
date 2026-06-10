<script setup>
import { useToasts } from '../stores/toasts'
const toasts = useToasts()
</script>

<template>
  <div class="toasts">
    <div
      v-for="t in toasts.items"
      :key="t.id"
      class="toast"
      :class="`toast-${t.type}`"
      @click="toasts.remove(t.id)"
    >
      {{ t.message }}
    </div>
  </div>
</template>
