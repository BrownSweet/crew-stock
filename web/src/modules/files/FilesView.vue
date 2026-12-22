<script setup lang="ts">
import { onMounted, ref } from "vue";
import { apiUrl, request } from "../../api/client";
import { dateTime } from "../../api/format";
import { state } from "../../api/state";
import type { FileItem } from "../../api/types";
import PageState from "../../components/PageState.vue";

const files = ref<FileItem[]>([]);
const loading = ref(true);
const error = ref("");
const uploadError = ref("");
const busy = ref(false);
const more = ref(false);
const preview = ref<FileItem | null>(null);

async function load(append = false) {
  if (!append) loading.value = true;
  error.value = "";
  try {
    const rows = await request<FileItem[]>(`/files?offset=${append ? files.value.length : 0}`);
    files.value = append ? [...files.value, ...rows] : rows;
    more.value = rows.length === 50;
  } catch (e) {
    error.value = (e as Error).message;
  } finally {
    loading.value = false;
  }
}

async function upload(event: Event) {
  const input = event.target as HTMLInputElement;
  const file = input.files?.[0];
  if (!file) return;
  busy.value = true;
  uploadError.value = "";
  const body = new FormData();
  body.append("file", file);
  try {
    await request("/files", { method: "POST", body });
    await load();
  } catch (e) {
    uploadError.value = (e as Error).message;
  } finally {
    busy.value = false;
    input.value = "";
  }
}
onMounted(() => load());
</script>
<template>
  <div class="page-heading">
    <div>
      <span class="eyebrow">SOURCE LIBRARY</span>
      <h1>文件资料</h1>
      <p>上传财报 PDF、电话会文稿、Excel 表格或 K 线截图，自动计算 SHA-256 指纹供工作流复用。</p>
    </div>
    <label v-if="state.auth.role !== 'viewer'" class="primary-link file-button">
      {{ busy ? "正在解析…" : "＋ 上传资料" }}
      <input
        type="file"
        :disabled="busy"
        accept=".txt,.md,.csv,.tsv,.json,.html,.htm,.pdf,.docx,.xlsx,.png,.jpg,.jpeg,.webp"
        @change="upload"
      />
    </label>
  </div>
  <p v-if="uploadError" class="notice error" role="alert">{{ uploadError }}</p>
  <p class="muted">
    支持 TXT / MD / CSV / JSON / HTML / PDF（含扫描页）/ DOCX / XLSX / PNG / JPG / WebP，单文件最大 20 MB。
  </p>
  <section class="panel">
    <PageState
      :loading="loading"
      :error="error"
      :empty="!files.length"
      empty-text="资料库还是空的，上传第一份研报或截图吧。"
      @retry="load()"
    >
      <div v-for="file in files" :key="file.id" class="run-row">
        <div class="run-symbol">{{ file.kind === "image" ? "▧" : "▱" }}</div>
        <div class="run-title">
          {{ file.filename }}
          <small>
            {{ (file.size_bytes / 1024).toFixed(1) }} KB · SHA256 {{ file.sha256.slice(0, 10) }}
            <template v-if="file.page_count"> · {{ file.page_count }} 页/表</template>
            <template v-if="file.kind === 'pdf' && !file.has_text"> · 扫描件（待视觉解析）</template>
            · {{ dateTime(file.created_at) }}
          </small>
        </div>
        <span class="file-kind">{{ file.kind }}</span>
        <el-button v-if="file.kind === 'image'" text @click="preview = file">预览</el-button>
        <a :href="apiUrl(`/files/${file.id}/download`)">下载 ↓</a>
      </div>
      <el-button v-if="more" @click="load(true)">加载更多</el-button>
    </PageState>
  </section>
  <el-dialog
    :model-value="!!preview"
    title="图片预览"
    width="min(760px, 92vw)"
    append-to-body
    @close="preview = null"
  >
    <img
      v-if="preview"
      :src="apiUrl(`/files/${preview.id}/download?inline=true`)"
      :alt="preview.filename"
      class="image-preview"
    />
  </el-dialog>
</template>
