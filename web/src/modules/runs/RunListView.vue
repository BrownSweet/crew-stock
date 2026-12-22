<script setup lang="ts">
import { onMounted, ref } from "vue";
import { request } from "../../api/client";
import { dateTime, queueLabel, statusLabel } from "../../api/format";
import { state } from "../../api/state";
import type { Run } from "../../api/types";
import PageState from "../../components/PageState.vue";

const runs = ref<Run[]>([]);
const queueFilter = ref<"all" | "fast" | "deep">("all");
const loading = ref(true);
const error = ref("");
const more = ref(false);
const busy = ref(false);

async function load(append = false) {
  if (append) busy.value = true;
  else loading.value = true;
  error.value = "";
  try {
    const query = new URLSearchParams({ offset: String(append ? runs.value.length : 0) });
    if (queueFilter.value !== "all") query.set("queue", queueFilter.value);
    const rows = await request<Run[]>(`/runs?${query.toString()}`);
    runs.value = append ? [...runs.value, ...rows] : rows;
    more.value = rows.length === 50;
  } catch (e) {
    error.value = (e as Error).message;
  } finally {
    loading.value = false;
    busy.value = false;
  }
}

function setQueue(value: "all" | "fast" | "deep") {
  queueFilter.value = value;
  void load(false);
}

onMounted(() => load());
</script>
<template>
  <div class="page-heading">
    <div>
      <span class="eyebrow">DUAL-QUEUE RUN HISTORY</span>
      <h1>运行队列</h1>
      <p>Fast 快筛通道与 Deep 深研通道独立排队、各自隔离执行，完整保留快照与结果。</p>
    </div>
    <div class="actions">
      <el-button @click="load()">刷新</el-button>
      <router-link v-if="state.auth.role !== 'viewer'" to="/runs/new" class="primary-link">
        ＋ 创建运行
      </router-link>
    </div>
  </div>
  <div class="filter-bar">
    <el-button :type="queueFilter === 'all' ? 'primary' : 'default'" @click="setQueue('all')">
      全部通道
    </el-button>
    <el-button :type="queueFilter === 'fast' ? 'primary' : 'default'" @click="setQueue('fast')">
      ⚡ FAST 快通道
    </el-button>
    <el-button :type="queueFilter === 'deep' ? 'primary' : 'default'" @click="setQueue('deep')">
      ▤ DEEP 深通道
    </el-button>
  </div>
  <section class="panel">
    <PageState
      :loading="loading"
      :error="error"
      :empty="!runs.length"
      empty-text="当前筛选下暂无运行记录。"
      @retry="load()"
    >
      <div v-for="run in runs" :key="run.id" class="run-row">
        <div class="run-symbol">{{ run.queue === "fast" ? "⚡" : "▤" }}</div>
        <router-link :to="`/runs/${run.id}`" class="run-title">
          {{ run.title }}
          <small>{{ run.model_snapshot.name }} · {{ dateTime(run.created_at) }}</small>
        </router-link>
        <span class="queue-pill" :class="run.queue">{{ queueLabel[run.queue] }}</span>
        <span class="status" :class="run.status">{{ statusLabel[run.status] }}</span>
        <router-link :to="`/runs/${run.id}`">查看 →</router-link>
      </div>
      <el-button v-if="more" :loading="busy" @click="load(true)">加载更多</el-button>
    </PageState>
  </section>
</template>
