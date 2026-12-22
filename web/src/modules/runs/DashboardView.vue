<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { request } from "../../api/client";
import { dateTime, queueLabel, statusLabel } from "../../api/format";
import { state } from "../../api/state";
import type { CollectorJob, Run, UsageReport, WorkersSnapshot, Workflow } from "../../api/types";
import PageState from "../../components/PageState.vue";

const loading = ref(true);
const error = ref("");
const runs = ref<Run[]>([]);
const workers = ref<WorkersSnapshot | null>(null);
const usage = ref<UsageReport | null>(null);
const workflows = ref<Workflow[]>([]);
const jobs = ref<CollectorJob[]>([]);

const alertCount = computed(() => jobs.value.filter((j) => j.alert_active).length);

async function load() {
  loading.value = true;
  error.value = "";
  try {
    const [r, w, wf, cj] = await Promise.all([
      request<Run[]>("/runs"),
      request<WorkersSnapshot>("/system/workers"),
      request<Workflow[]>("/workflows"),
      request<CollectorJob[]>("/collectors/jobs"),
    ]);
    runs.value = r;
    workers.value = w;
    workflows.value = wf;
    jobs.value = cj;
    if (state.auth.role === "admin") {
      usage.value = await request<UsageReport>("/usage");
    }
  } catch (e) {
    error.value = (e as Error).message;
  } finally {
    loading.value = false;
  }
}
onMounted(load);
</script>
<template>
  <div class="page-heading">
    <div>
      <span class="eyebrow">ZHANGZUI OVERVIEW</span>
      <h1>{{ state.config.project_name }}工作台</h1>
      <p>{{ state.config.subtitle }}</p>
    </div>
    <router-link v-if="state.auth.role !== 'viewer'" to="/runs/new" class="primary-link">
      ＋ 发起运行
    </router-link>
  </div>
  <PageState :loading="loading" :error="error" @retry="load">
    <p v-if="alertCount > 0" class="notice error" role="alert">
      当前有 {{ alertCount }} 个定时采集任务触发异常/静默告警，请前往
      <router-link to="/collectors">采集调度</router-link> 排查。
    </p>
    <section class="hero-panel">
      <div>
        <span class="eyebrow">DUAL-LANE ENGINE READY</span>
        <h2>快慢双通道就位，<br />研究与信号一体流转。</h2>
        <p>
          Fast 通道 5–10 秒直调模型快筛观点与异动；<br />
          Deep 通道子进程隔离运行 CrewAI 1.15.30 深度财报研判，互不阻塞。
        </p>
        <router-link v-if="state.auth.role !== 'viewer'" to="/runs/new">
          发起一次测试运行 <span>↗</span>
        </router-link>
      </div>
      <div class="flow-visual" aria-label="数据采集、双通道引擎、结构化信号与成绩单">
        <div class="flow-node">
          ⟳ <span>Collector 采集<small>X / 长桥 / SEC / 加密</small></span>
        </div>
        <div class="flow-line" />
        <div class="flow-node highlighted">
          ✳ <span>Fast ∥ Deep 引擎<small>直调快筛 / CrewAI 1.15.30</small></span>
          <span class="flow-dot" />
        </div>
        <div class="flow-line" />
        <div class="flow-node">
          ▤ <span>结构化研判与信号<small>逐字溯源 / 成绩单 / Webhook</small></span>
        </div>
      </div>
    </section>

    <div class="stats-grid">
      <div class="stat-card">
        <span>Fast 快通道 Worker</span>
        <strong
          class="worker-value"
          :class="{ error: !workers?.lanes.worker_fast?.alive }"
        >
          <i :class="{ alive: workers?.lanes.worker_fast?.alive }" />
          {{ workers?.lanes.worker_fast?.alive ? "在线" : "离线" }}
        </strong>
        <small>低延迟直调通道，秒级消费快筛任务</small>
      </div>
      <div class="stat-card">
        <span>Deep 深通道 Worker</span>
        <strong
          class="worker-value"
          :class="{ error: !workers?.lanes.worker_deep?.alive }"
        >
          <i :class="{ alive: workers?.lanes.worker_deep?.alive }" />
          {{ workers?.lanes.worker_deep?.alive ? "在线" : "离线" }}
        </strong>
        <small>spawn 子进程隔离，专跑 CrewAI Flow</small>
      </div>
      <div class="stat-card">
        <span>Collector 采集调度</span>
        <strong class="worker-value" :class="{ error: !workers?.collector_alive }">
          <i :class="{ alive: workers?.collector_alive }" />
          {{ workers?.collector_alive ? "在线" : "离线" }}
        </strong>
        <small>已配置 {{ jobs.length }} 个任务 · {{ alertCount }} 项告警</small>
      </div>
      <div class="stat-card">
        <span>{{ state.auth.role === "admin" ? "累计模型调用" : "已注册工作流" }}</span>
        <strong>
          {{
            state.auth.role === "admin"
              ? usage?.total_calls || 0
              : workflows.length.toString().padStart(2, "0")
          }}
        </strong>
        <small>
          {{
            state.auth.role === "admin"
              ? `已注册 ${workflows.length} 个工作流 · 4 能力槽位`
              : "支持 Fast / Deep 双队列"
          }}
        </small>
      </div>
    </div>

    <section class="panel">
      <div class="section-heading">
        <div>
          <span class="eyebrow">RECENT EXECUTIONS</span>
          <h2>最近运行</h2>
        </div>
        <router-link to="/runs">查看全部 →</router-link>
      </div>
      <PageState
        :empty="!runs.length"
        empty-text="还没有运行记录。先在「系统设置」配置模型并绑定能力槽位，再发起一次运行。"
      >
        <div v-for="run in runs.slice(0, 6)" :key="run.id" class="run-row">
          <div class="run-symbol">{{ run.queue === "fast" ? "⚡" : "▤" }}</div>
          <router-link :to="`/runs/${run.id}`" class="run-title">
            {{ run.title }}
            <small>{{ run.model_snapshot.name }} · {{ dateTime(run.created_at) }}</small>
          </router-link>
          <span class="queue-pill" :class="run.queue">{{ queueLabel[run.queue] }}</span>
          <span class="status" :class="run.status">{{ statusLabel[run.status] }}</span>
          <router-link :to="`/runs/${run.id}`" aria-label="查看运行详情">↗</router-link>
        </div>
      </PageState>
    </section>

    <div class="info-grid">
      <section class="panel">
        <span class="eyebrow">PHASE 1 COMPLETE · BASELINE</span>
        <h3>第一阶段基础框架能力</h3>
        <p class="muted">
          已完成 CrewAI 1.15.30 升级、MySQL 8 + Alembic 规范库、Fernet 加密多模型 4 槽位路由、
          Fast/Deep 双通道隔离 Worker、SSE 实时进度流、Collector 定时调度与多角色邀请码认证。
        </p>
      </section>
      <section class="panel">
        <span class="eyebrow">PHASE 2 ROADMAP</span>
        <h3>第二阶段业务适配预留口</h3>
        <p class="muted">
          后续将在此底座直接接入：港美股/加密统一标的池、RSSHub(X) + 长桥 18 项 + SEC + 加密衍生品采集器、
          统一「张嘴信号卡」、事前冻结胜率成绩单及推送至喂饭（jiami）的签名 Webhook。
        </p>
      </section>
    </div>
  </PageState>
</template>
