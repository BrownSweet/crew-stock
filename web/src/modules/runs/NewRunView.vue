<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { post, request } from "../../api/client";
import { queueLabel } from "../../api/format";
import type { FileItem, Run, Workflow } from "../../api/types";
import PageState from "../../components/PageState.vue";

const router = useRouter();
const workflows = ref<Workflow[]>([]);
const files = ref<FileItem[]>([]);
const workflowId = ref("fast_signal_extract");
const title = ref("快筛信号分析");
const text = ref("");
const selected = ref<string[]>([]);
const loading = ref(true);
const busy = ref(false);
const error = ref("");
const submitError = ref("");
const moreFiles = ref(false);

const activeWorkflow = computed(() => workflows.value.find((w) => w.id === workflowId.value) || null);
const selectableFiles = computed(() =>
  files.value.filter((f) => activeWorkflow.value?.accepts_images || f.kind !== "image"),
);

watch(activeWorkflow, (wf) => {
  if (!wf) return;
  title.value = wf.name;
  if (!wf.accepts_images) {
    const allowed = new Set(selectableFiles.value.map((f) => f.id));
    selected.value = selected.value.filter((id) => allowed.has(id));
  }
});

async function load() {
  loading.value = true;
  error.value = "";
  try {
    [workflows.value, files.value] = await Promise.all([
      request<Workflow[]>("/workflows"),
      request<FileItem[]>("/files"),
    ]);
    moreFiles.value = files.value.length === 50;
    if (workflows.value.length) {
      workflowId.value = workflows.value[0]!.id;
      title.value = workflows.value[0]!.name;
    }
  } catch (e) {
    error.value = (e as Error).message;
  } finally {
    loading.value = false;
  }
}

async function loadFiles() {
  try {
    const rows = await request<FileItem[]>(`/files?offset=${files.value.length}`);
    files.value.push(...rows);
    moreFiles.value = rows.length === 50;
  } catch (e) {
    submitError.value = (e as Error).message;
  }
}

async function submit() {
  busy.value = true;
  submitError.value = "";
  try {
    const run = await post<Run>("/runs", {
      workflow_id: workflowId.value,
      title: title.value,
      text: text.value,
      file_ids: selected.value,
    });
    await router.push(`/runs/${run.id}`);
  } catch (e) {
    submitError.value = (e as Error).message;
  } finally {
    busy.value = false;
  }
}
onMounted(load);
</script>
<template>
  <div class="page-heading">
    <div>
      <span class="eyebrow">NEW EXECUTION</span>
      <h1>创建运行</h1>
      <p>选择 Fast 快通道或 Deep 深研通道，提交后可在详情页通过 SSE 实时追踪进度。</p>
    </div>
  </div>
  <PageState :loading="loading" :error="error" @retry="load">
    <div class="editor-grid">
      <form class="panel editor-form" @submit.prevent="submit">
        <label for="workflow">工作流</label>
        <el-select id="workflow" v-model="workflowId">
          <el-option
            v-for="item in workflows"
            :key="item.id"
            :value="item.id"
            :label="`[${item.queue.toUpperCase()}] ${item.name}`"
          />
        </el-select>
        <label for="run-title">任务标题</label>
        <el-input id="run-title" v-model="title" maxlength="120" required />
        <label for="source">输入文字（推文 / 财报摘录 / 研报正文）</label>
        <el-input
          id="source"
          v-model="text"
          type="textarea"
          :rows="11"
          maxlength="120000"
          show-word-limit
          placeholder="粘贴需要分析的推文、快讯、公告或财报摘录…"
        />
        <label for="documents">
          附加资料{{ activeWorkflow?.accepts_images ? "（支持文档与图表截图）" : "（仅限文本/PDF/DOCX/XLSX）" }}
        </label>
        <el-select
          id="documents"
          v-model="selected"
          multiple
          filterable
          placeholder="可选，最多 6 个文件"
        >
          <el-option
            v-for="file in selectableFiles"
            :key="file.id"
            :label="`[${file.kind}] ${file.filename}`"
            :value="file.id"
          />
        </el-select>
        <div class="form-helper">
          <router-link to="/files">上传新资料 ↗</router-link>
          <el-button v-if="moreFiles" text @click="loadFiles">加载更多文件</el-button>
        </div>
        <p v-if="submitError" class="error" role="alert">{{ submitError }}</p>
        <div class="form-bottom">
          <span class="muted">提交后关闭页面任务仍在后台独立 Worker 中运行。</span>
          <el-button
            type="primary"
            native-type="submit"
            :loading="busy"
            :disabled="!text.trim() && !selected.length"
          >
            开始运行 →
          </el-button>
        </div>
      </form>
      <aside class="panel guidance">
        <span class="eyebrow">WORKFLOW SPEC</span>
        <h3>{{ activeWorkflow?.name || "工作流说明" }}</h3>
        <p v-if="activeWorkflow" class="muted">{{ activeWorkflow.description }}</p>
        <div v-if="activeWorkflow" class="spec-meta">
          <span class="queue-pill" :class="activeWorkflow.queue">
            {{ queueLabel[activeWorkflow.queue] }}
          </span>
          <span class="status">槽位：{{ activeWorkflow.purpose }}</span>
        </div>
        <ol>
          <li>
            <strong>选择通道</strong>
            <p>Fast 通道直调网关 5–10 秒出卡；Deep 通道子进程隔离跑 CrewAI 1.15.30。</p>
          </li>
          <li>
            <strong>防幻觉校验</strong>
            <p>所有结构化结果经过 Pydantic 强校验，拒绝编造原句之外的数据。</p>
          </li>
          <li>
            <strong>快照可复现</strong>
            <p>每次运行冻结输入与模型配置快照，失败可基于原快照一键重试。</p>
          </li>
        </ol>
        <router-link to="/settings">前往配置模型与能力槽位 →</router-link>
      </aside>
    </div>
  </PageState>
</template>
