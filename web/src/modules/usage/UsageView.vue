<script setup lang="ts">
import { onMounted, ref } from "vue";
import { request } from "../../api/client";
import { dateTime, unknown } from "../../api/format";
import type { UsageReport } from "../../api/types";
import PageState from "../../components/PageState.vue";

const report = ref<UsageReport | null>(null);
const loading = ref(true);
const error = ref("");
const more = ref(false);

async function load(append = false) {
  if (!append) loading.value = true;
  error.value = "";
  try {
    const next = await request<UsageReport>(
      `/usage?offset=${append ? report.value?.items.length || 0 : 0}`,
    );
    more.value = next.items.length === 50;
    report.value =
      append && report.value ? { ...next, items: [...report.value.items, ...next.items] } : next;
  } catch (e) {
    error.value = (e as Error).message;
  } finally {
    loading.value = false;
  }
}
onMounted(() => load());
</script>
<template>
  <div class="page-heading">
    <div>
      <span class="eyebrow">MODEL OBSERVABILITY</span>
      <h1>模型用量</h1>
      <p>记录每次快筛、视觉解析与深度研究的 Token 消耗与成本估算。</p>
    </div>
    <el-button @click="load()">刷新</el-button>
  </div>
  <PageState :loading="loading" :error="error" @retry="load()">
    <template v-if="report">
      <div class="stats-grid three">
        <div class="stat-card">
          <span>累计调用</span>
          <strong>{{ report.total_calls }}</strong>
        </div>
        <div class="stat-card">
          <span>已知费用合计 / USD</span>
          <strong>{{ report.known_cost == null ? "未知" : report.known_cost.toFixed(6) }}</strong>
          <small>按每次调用的模型单价快照计算</small>
        </div>
        <div class="stat-card">
          <span>费用未知的调用</span>
          <strong>{{ report.unknown_cost_calls }}</strong>
          <small>服务商未返回用量或未配置价格</small>
        </div>
      </div>
      <section class="panel">
        <PageState
          :empty="!report.items.length"
          empty-text="还没有模型调用记录。模型连接测试与工作流调用会自动记录于此。"
        >
          <div class="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>模型 / 能力槽位</th>
                  <th>状态</th>
                  <th>输入 / 输出 Token</th>
                  <th>耗时</th>
                  <th>估算 USD</th>
                  <th>时间</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="row in report.items" :key="row.id">
                  <td>
                    <router-link v-if="row.run_id" :to="`/runs/${row.run_id}`">
                      {{ row.model }}
                    </router-link>
                    <span v-else>{{ row.model }}</span>
                    <small>{{ row.purpose === "connection_test" ? "连接测试" : row.purpose }}</small>
                  </td>
                  <td>
                    {{
                      row.status === "succeeded"
                        ? "成功"
                        : row.status === "pending"
                          ? "调用中"
                          : row.status === "interrupted"
                            ? "中断"
                            : "失败"
                    }}
                  </td>
                  <td>{{ unknown(row.input_tokens) }} / {{ unknown(row.output_tokens) }}</td>
                  <td>{{ (row.duration_ms / 1000).toFixed(2) }} s</td>
                  <td>{{ row.estimated_cost == null ? "未知" : row.estimated_cost.toFixed(6) }}</td>
                  <td>{{ dateTime(row.created_at) }}</td>
                </tr>
              </tbody>
            </table>
          </div>
          <el-button v-if="more" @click="load(true)">加载更多</el-button>
        </PageState>
      </section>
    </template>
  </PageState>
</template>
