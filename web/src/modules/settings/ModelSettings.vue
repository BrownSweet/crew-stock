<script setup lang="ts">
import { onMounted, reactive, ref } from "vue";
import { del, post, put, request } from "../../api/client";
import type { ModelProfile, PurposeSpec } from "../../api/types";
import PageState from "../../components/PageState.vue";

const profiles = ref<ModelProfile[]>([]);
const purposes = ref<PurposeSpec[]>([]);
const bindings = ref<Record<string, string>>({});
const loading = ref(true);
const error = ref("");
const actionError = ref("");
const message = ref("");
const saving = ref(false);
const testing = ref("");
const editing = ref("");

const defaults = () => ({
  name: "",
  base_url: "https://api.deepseek.com/v1",
  model: "",
  api_key: "",
  timeout_seconds: 120,
  default_max_tokens: 8192,
  supports_vision: false,
  disable_thinking: false,
  input_price: "" as string | number,
  output_price: "" as string | number,
});
const form = reactive(defaults());

async function load() {
  loading.value = true;
  error.value = "";
  try {
    [profiles.value, purposes.value, bindings.value] = await Promise.all([
      request<ModelProfile[]>("/models"),
      request<PurposeSpec[]>("/purposes"),
      request<Record<string, string>>("/models/bindings/all"),
    ]);
  } catch (e) {
    error.value = (e as Error).message;
  } finally {
    loading.value = false;
  }
}

function edit(profile: ModelProfile) {
  editing.value = profile.id;
  Object.assign(form, profile, {
    api_key: "",
    input_price: profile.input_price ?? "",
    output_price: profile.output_price ?? "",
  });
  message.value = "";
  actionError.value = "";
}

function reset() {
  editing.value = "";
  Object.assign(form, defaults());
}

async function save() {
  saving.value = true;
  actionError.value = "";
  message.value = "";
  try {
    const payload = {
      name: form.name,
      base_url: form.base_url,
      model: form.model,
      api_key: form.api_key || null,
      timeout_seconds: Number(form.timeout_seconds),
      default_max_tokens: Number(form.default_max_tokens),
      supports_vision: Boolean(form.supports_vision),
      disable_thinking: Boolean(form.disable_thinking),
      input_price: form.input_price === "" ? null : Number(form.input_price),
      output_price: form.output_price === "" ? null : Number(form.output_price),
    };
    if (editing.value) await put(`/models/${editing.value}`, payload);
    else await post("/models", payload);
    reset();
    await load();
    message.value = "模型已加密保存。请在下方将其绑定到对应能力槽位。";
  } catch (e) {
    actionError.value = (e as Error).message;
  } finally {
    saving.value = false;
  }
}

async function test(profile: ModelProfile) {
  testing.value = profile.id;
  actionError.value = "";
  message.value = "";
  try {
    await post(`/models/${profile.id}/test`, {});
    message.value = `${profile.name} 连接测试通过（已记录一次用量）`;
  } catch (e) {
    actionError.value = (e as Error).message;
  } finally {
    testing.value = "";
  }
}

async function remove(profile: ModelProfile) {
  actionError.value = "";
  try {
    await del(`/models/${profile.id}`);
    await load();
    message.value = `已删除模型配置 ${profile.name}`;
  } catch (e) {
    actionError.value = (e as Error).message;
  }
}

async function bind(purposeId: string) {
  actionError.value = "";
  message.value = "";
  try {
    await put(`/models/bindings/${purposeId}`, { profile_id: bindings.value[purposeId] });
    message.value = `能力槽位 ${purposeId} 绑定已更新`;
  } catch (e) {
    actionError.value = (e as Error).message;
  }
}
onMounted(load);
</script>
<template>
  <PageState :loading="loading" :error="error" @retry="load">
    <p v-if="actionError" class="notice error" role="alert">{{ actionError }}</p>
    <p v-if="message" class="notice" role="status">{{ message }}</p>

    <section class="panel">
      <div class="section-heading">
        <h2>已配置模型</h2>
        <span class="muted">Fernet 加密保存 · 兼容任意 OpenAI 协议供应商</span>
      </div>
      <div v-for="profile in profiles" :key="profile.id" class="model-row">
        <div>
          <strong>{{ profile.name }}</strong>
          <small>{{ profile.model }} · {{ profile.base_url }}</small>
          <small>
            最大输出 {{ profile.default_max_tokens }} tokens · 超时 {{ profile.timeout_seconds }} 秒
            <template v-if="profile.supports_vision"> · 支持视觉</template>
            <template v-if="profile.disable_thinking"> · 关闭思考模式</template>
          </small>
        </div>
        <div class="actions">
          <el-button :loading="testing === profile.id" @click="test(profile)">测试连接</el-button>
          <el-button @click="edit(profile)">编辑</el-button>
          <el-button type="danger" plain @click="remove(profile)">删除</el-button>
        </div>
      </div>
      <div v-if="!profiles.length" class="state-block">尚未配置模型，请在下方添加。</div>
    </section>

    <form class="panel editor-form" @submit.prevent="save">
      <h2>{{ editing ? "编辑模型" : "添加模型" }}</h2>
      <div class="form-grid">
        <div>
          <label for="model-name">配置名称</label>
          <el-input
            id="model-name"
            v-model="form.name"
            placeholder="例如：DeepSeek 快筛 / Gemini 视觉"
            maxlength="80"
            required
          />
        </div>
        <div>
          <label for="model-id">模型 ID</label>
          <el-input
            id="model-id"
            v-model="form.model"
            placeholder="例如：deepseek-chat / deepseek-flash"
            maxlength="120"
            required
          />
        </div>
      </div>
      <label for="base-url">API 根地址</label>
      <el-input
        id="base-url"
        v-model="form.base_url"
        placeholder="https://api.deepseek.com/v1"
        required
      />
      <label for="api-key">API Key {{ editing ? "（留空保留原加密密钥）" : "" }}</label>
      <el-input
        id="api-key"
        v-model="form.api_key"
        type="password"
        show-password
        autocomplete="new-password"
        :required="!editing"
      />
      <div class="form-grid three">
        <div>
          <label for="timeout">超时 / 秒</label>
          <input id="timeout" v-model.number="form.timeout_seconds" type="number" min="5" max="600" required />
        </div>
        <div>
          <label for="max-tokens">默认最大输出 Token</label>
          <input
            id="max-tokens"
            v-model.number="form.default_max_tokens"
            type="number"
            min="256"
            max="65536"
            required
          />
        </div>
        <div class="checkbox-field">
          <label><input v-model="form.supports_vision" type="checkbox" /> 支持图片/多模态输入</label>
          <label><input v-model="form.disable_thinking" type="checkbox" /> 关闭思考模式（DeepSeek 兼容）</label>
        </div>
      </div>
      <div class="form-grid">
        <div>
          <label for="input-price">输入 USD / 百万 Token（可选）</label>
          <input id="input-price" v-model="form.input_price" type="number" min="0" step="any" placeholder="留空表示未知" />
        </div>
        <div>
          <label for="output-price">输出 USD / 百万 Token（可选）</label>
          <input id="output-price" v-model="form.output_price" type="number" min="0" step="any" placeholder="留空表示未知" />
        </div>
      </div>
      <div class="form-bottom">
        <span class="muted">保存不会产生调用；点击「测试连接」验证真实可用性。</span>
        <div class="actions">
          <el-button v-if="editing" @click="reset">取消编辑</el-button>
          <el-button type="primary" native-type="submit" :loading="saving">保存模型</el-button>
        </div>
      </div>
    </form>

    <section class="panel editor-form">
      <h2>4 能力槽位路由绑定</h2>
      <p class="muted">按能力分层分配模型：快筛省钱提速，深研强推理，新运行自动冻结当前绑定快照。</p>
      <div v-for="slot in purposes" :key="slot.id" class="binding-row">
        <div>
          <label :for="`binding-${slot.id}`">
            {{ slot.name }} <code>{{ slot.id }}</code>
          </label>
          <small class="muted">{{ slot.description }}</small>
        </div>
        <el-select :id="`binding-${slot.id}`" v-model="bindings[slot.id]" placeholder="选择模型">
          <el-option
            v-for="profile in profiles"
            :key="profile.id"
            :label="`${profile.name} (${profile.model})`"
            :value="profile.id"
            :disabled="slot.requires_vision && !profile.supports_vision"
          />
        </el-select>
        <el-button :disabled="!bindings[slot.id]" @click="bind(slot.id)">保存绑定</el-button>
      </div>
    </section>
  </PageState>
</template>
