<script setup lang="ts">
import { onMounted, reactive, ref } from "vue";
import { del, post, request } from "../../api/client";
import { dateTime } from "../../api/format";
import { state } from "../../api/state";
import type { CollectorJob, CollectorType } from "../../api/types";
import PageState from "../../components/PageState.vue";

const types = ref<CollectorType[]>([]);
const jobs = ref<CollectorJob[]>([]);
const loading = ref(true);
const error = ref("");
const actionError = ref("");
const message = ref("");
const saving = ref(false);
const triggering = ref("");

const form = reactive({
  name: "长桥与 RSSHub 环境巡检",
  collector_type: "system_probe",
  interval_seconds: 300,
  enabled: false,
  check_rsshub: false,
});

async function load() {
  loading.value = true;
  error.value = "";
  try {
    [types.value, jobs.value] = await Promise.all([
      request<CollectorType[]>("/collectors/types"),
      request<CollectorJob[]>("/collectors/jobs"),
    ]);
    if (types.value.length && !types.value.some((t) => t.type === form.collector_type)) {
      form.collector_type = types.value[0]!.type;
      form.interval_seconds = types.value[0]!.default_interval_seconds;
    }
  } catch (e) {
    error.value = (e as Error).message;
  } finally {
    loading.value = false;
  }
}

async function createJob() {
  saving.value = true;
  actionError.value = "";
  message.value = "";
  try {
    await post("/collectors/jobs", {
      name: form.name,
      collector_type: form.collector_type,
      interval_seconds: Number(form.interval_seconds),
      enabled: form.enabled,
      config_json: { check_rsshub: form.check_rsshub },
    });
    message.value = "采集任务已创建";
    await load();
  } catch (e) {
    actionError.value = (e as Error).message;
  } finally {
    saving.value = false;
  }
}

async function toggle(job: CollectorJob) {
  actionError.value = "";
  try {
    await post(`/collectors/jobs/${job.id}/toggle`, { enabled: !job.enabled });
    await load();
  } catch (e) {
    actionError.value = (e as Error).message;
  }
}

async function trigger(job: CollectorJob) {
  triggering.value = job.id;
  actionError.value = "";
  message.value = "";
  try {
    const res = await post<{ status: string; message: string }>(
      `/collectors/jobs/${job.id}/trigger`,
      {},
    );
    message.value = `${job.name} 执行结果（${res.status}）：${res.message}`;
    await load();
  } catch (e) {
    actionError.value = (e as Error).message;
  } finally {
    triggering.value = "";
  }
}

async function remove(job: CollectorJob) {
  actionError.value = "";
  try {
    await del(`/collectors/jobs/${job.id}`);
    await load();
  } catch (e) {
    actionError.value = (e as Error).message;
  }
}

onMounted(load);
</script>
<template>
  <div class="page-heading">
    <div>
      <span class="eyebrow">COLLECTOR SCHEDULER</span>
      <h1>采集调度</h1>
      <p>独立 Collector 进程按间隔拉取外部信源，自动追踪连续失败与静默断流告警。</p>
    </div>
    <el-button @click="load">刷新</el-button>
  </div>
  <PageState :loading="loading" :error="error" @retry="load">
    <p v-if="actionError" class="notice error" role="alert">{{ actionError }}</p>
    <p v-if="message" class="notice" role="status">{{ message }}</p>

    <section class="panel">
      <div class="section-heading">
        <h2>定时采集任务</h2>
        <span class="muted">已注册 {{ types.length }} 类采集插件</span>
      </div>
      <PageState
        :empty="!jobs.length"
        empty-text="尚未创建定时采集任务。管理员可在下方新增巡检或数据源轮询任务。"
      >
        <div v-for="job in jobs" :key="job.id" class="model-row">
          <div>
            <strong>
              {{ job.name }}
              <span v-if="job.alert_active" class="status failed">告警中</span>
              <span v-else class="status" :class="job.last_status === 'ok' ? 'succeeded' : ''">
                {{ job.enabled ? "已启用" : "已暂停" }} · {{ job.last_status }}
              </span>
            </strong>
            <small>
              插件：{{ job.collector_type }} · 每 {{ job.interval_seconds }} 秒 · 连续异常
              {{ job.consecutive_failures }} 次
            </small>
            <small v-if="job.last_message">最近结果：{{ job.last_message }}</small>
            <small>
              上次运行：{{ dateTime(job.last_run_at) }} · 下次计划：{{ dateTime(job.next_run_at) }}
            </small>
          </div>
          <div v-if="state.auth.role === 'admin'" class="actions">
            <el-button :loading="triggering === job.id" @click="trigger(job)">立即执行</el-button>
            <el-button @click="toggle(job)">{{ job.enabled ? "暂停" : "启用" }}</el-button>
            <el-button type="danger" plain @click="remove(job)">删除</el-button>
          </div>
        </div>
      </PageState>
    </section>

    <form v-if="state.auth.role === 'admin'" class="panel editor-form" @submit.prevent="createJob">
      <h2>新建定时采集任务</h2>
      <div class="form-grid">
        <div>
          <label for="job-name">任务名称</label>
          <el-input id="job-name" v-model="form.name" maxlength="100" required />
        </div>
        <div>
          <label for="job-type">采集器类型</label>
          <el-select id="job-type" v-model="form.collector_type">
            <el-option
              v-for="t in types"
              :key="t.type"
              :value="t.type"
              :label="`${t.name} (${t.type})`"
            />
          </el-select>
        </div>
      </div>
      <div class="form-grid three">
        <div>
          <label for="job-interval">轮询间隔 / 秒（15–86400）</label>
          <input
            id="job-interval"
            v-model.number="form.interval_seconds"
            type="number"
            min="15"
            max="86400"
            required
          />
        </div>
        <div class="checkbox-field">
          <label><input v-model="form.check_rsshub" type="checkbox" /> 同步探测内网 RSSHub 健康状态</label>
        </div>
        <div class="checkbox-field">
          <label><input v-model="form.enabled" type="checkbox" /> 创建后立即启用自动调度</label>
        </div>
      </div>
      <div class="form-bottom">
        <span class="muted">Phase 2 将在此列表直接插拔 RSSHub(X)、长桥公告、SEC EDGAR 与加密衍生品采集器。</span>
        <el-button type="primary" native-type="submit" :loading="saving">创建任务</el-button>
      </div>
    </form>
  </PageState>
</template>
