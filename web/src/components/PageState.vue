<script setup lang="ts">
defineProps<{
  loading?: boolean;
  error?: string;
  empty?: boolean;
  emptyText?: string;
}>();
defineEmits<{ retry: [] }>();
</script>
<template>
  <div v-if="loading" class="state-block" role="status">正在加载…</div>
  <div v-else-if="error" class="state-block error" role="alert">
    <p>{{ error }}</p>
    <el-button @click="$emit('retry')">重试</el-button>
  </div>
  <div v-else-if="empty" class="state-block">{{ emptyText || "暂无记录" }}</div>
  <slot v-else />
</template>
