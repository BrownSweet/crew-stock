<script setup lang="ts">
import { onMounted } from "vue";
import { useRoute } from "vue-router";
import AppLayout from "./layouts/AppLayout.vue";
import { refreshConfig } from "./api/state";

const route = useRoute();
onMounted(() => {
  void refreshConfig().catch(() => {});
});
</script>
<template>
  <router-view v-if="route.path === '/login'" />
  <AppLayout v-else><router-view /></AppLayout>
</template>
