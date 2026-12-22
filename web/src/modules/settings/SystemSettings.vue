<script setup lang="ts">
import { onMounted, ref } from "vue";
import { put, request } from "../../api/client";
import { refreshConfig, state } from "../../api/state";

const name = ref("");
const subtitle = ref("");
const error = ref("");
const message = ref("");
const busy = ref(false);

onMounted(async () => {
  try {
    await refreshConfig();
    name.value = state.config.project_name;
    subtitle.value = state.config.subtitle;
  } catch (e) {
    error.value = (e as Error).message;
  }
});

async function save() {
  busy.value = true;
  error.value = "";
  message.value = "";
  try {
    await put("/system/config", { project_name: name.value, subtitle: subtitle.value });
    await refreshConfig();
    message.value = "系统品牌设置已保存";
  } catch (e) {
    error.value = (e as Error).message;
  } finally {
    busy.value = false;
  }
}

async function upload(event: Event) {
  const input = event.target as HTMLInputElement;
  const file = input.files?.[0];
  if (!file) return;
  busy.value = true;
  error.value = "";
  const body = new FormData();
  body.append("file", file);
  try {
    await request("/system/icon", { method: "PUT", body });
    await refreshConfig();
    message.value = "项目图标已更新";
  } catch (e) {
    error.value = (e as Error).message;
  } finally {
    busy.value = false;
    input.value = "";
  }
}
</script>
<template>
  <form class="panel editor-form compact-form" @submit.prevent="save">
    <h2>项目品牌外观</h2>
    <label for="project-name">项目名称</label>
    <el-input id="project-name" v-model="name" maxlength="80" required />
    <label for="project-subtitle">副标题</label>
    <el-input id="project-subtitle" v-model="subtitle" maxlength="160" required />
    <label for="project-icon">项目图标</label>
    <input
      id="project-icon"
      type="file"
      accept=".png,.jpg,.jpeg,.webp,.ico"
      :disabled="busy"
      @change="upload"
    />
    <p class="muted">最大 1 MB，自动缩放为 256 px 以内 PNG。</p>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <p v-if="message" role="status">{{ message }}</p>
    <div>
      <el-button type="primary" native-type="submit" :loading="busy">保存设置</el-button>
    </div>
  </form>
</template>
