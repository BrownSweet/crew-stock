<script setup lang="ts">
import { onMounted, reactive, ref } from "vue";
import { del, patch, post, request } from "../../api/client";
import { dateTime, roleLabel } from "../../api/format";
import type { InviteItem, UserInfo } from "../../api/types";
import PageState from "../../components/PageState.vue";

const users = ref<UserInfo[]>([]);
const invites = ref<InviteItem[]>([]);
const loading = ref(true);
const error = ref("");
const actionError = ref("");
const message = ref("");
const creating = ref(false);

const inviteForm = reactive({
  role: "viewer" as "member" | "viewer",
  max_uses: 5,
  expires_in_hours: 168,
  note: "",
});

async function load() {
  loading.value = true;
  error.value = "";
  try {
    [users.value, invites.value] = await Promise.all([
      request<UserInfo[]>("/auth/users"),
      request<InviteItem[]>("/auth/invites"),
    ]);
  } catch (e) {
    error.value = (e as Error).message;
  } finally {
    loading.value = false;
  }
}

async function createInvite() {
  creating.value = true;
  actionError.value = "";
  message.value = "";
  try {
    const created = await post<InviteItem>("/auth/invites", {
      role: inviteForm.role,
      max_uses: Number(inviteForm.max_uses),
      expires_in_hours: Number(inviteForm.expires_in_hours),
      note: inviteForm.note,
    });
    inviteForm.note = "";
    message.value = `邀请码已生成：${created.code}`;
    await load();
  } catch (e) {
    actionError.value = (e as Error).message;
  } finally {
    creating.value = false;
  }
}

async function revokeInvite(code: string) {
  actionError.value = "";
  try {
    await del(`/auth/invites/${code}`);
    await load();
  } catch (e) {
    actionError.value = (e as Error).message;
  }
}

async function toggleActive(user: UserInfo) {
  actionError.value = "";
  try {
    await patch(`/auth/users/${user.id}`, { is_active: !user.is_active });
    await load();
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

    <form class="panel editor-form" @submit.prevent="createInvite">
      <h2>生成小圈子邀请码</h2>
      <p class="muted">受邀成员在登录页切换「邀请码注册」即可加入；已预留 plan_tier 字段供后续升级订阅。</p>
      <div class="form-grid three">
        <div>
          <label for="invite-role">赋予角色</label>
          <el-select id="invite-role" v-model="inviteForm.role">
            <el-option value="viewer" label="只读访客（仅看信号与研报）" />
            <el-option value="member" label="成员（可上传资料与发起运行）" />
          </el-select>
        </div>
        <div>
          <label for="invite-uses">最大使用人数</label>
          <input id="invite-uses" v-model.number="inviteForm.max_uses" type="number" min="1" max="500" required />
        </div>
        <div>
          <label for="invite-hours">有效期 / 小时</label>
          <input id="invite-hours" v-model.number="inviteForm.expires_in_hours" type="number" min="1" max="8760" required />
        </div>
      </div>
      <label for="invite-note">备注（可选）</label>
      <el-input id="invite-note" v-model="inviteForm.note" placeholder="例如：首批种子内测群" maxlength="120" />
      <div class="form-bottom">
        <span class="muted">撤销后的邀请码不可再用，不影响已注册账号。</span>
        <el-button type="primary" native-type="submit" :loading="creating">生成邀请码</el-button>
      </div>
    </form>

    <section class="panel">
      <h2>邀请码列表</h2>
      <PageState :empty="!invites.length" empty-text="还没有生成过邀请码。">
        <div v-for="inv in invites" :key="inv.code" class="model-row">
          <div>
            <strong class="invite-code">{{ inv.code }}</strong>
            <small>
              角色：{{ roleLabel[inv.role] }} · 已用 {{ inv.used_count }}/{{ inv.max_uses }} ·
              过期时间：{{ dateTime(inv.expires_at) }}
              <template v-if="inv.note"> · {{ inv.note }}</template>
            </small>
          </div>
          <div class="actions">
            <span v-if="inv.revoked" class="status failed">已撤销</span>
            <el-button v-else type="danger" plain @click="revokeInvite(inv.code)">撤销</el-button>
          </div>
        </div>
      </PageState>
    </section>

    <section class="panel">
      <h2>已注册成员（{{ users.length }}）</h2>
      <div v-for="u in users" :key="u.id" class="model-row">
        <div>
          <strong>
            {{ u.username }}
            <span class="status">{{ roleLabel[u.role] }}</span>
            <span class="status">{{ u.plan_tier.toUpperCase() }}</span>
          </strong>
          <small>创建于 {{ dateTime(u.created_at) }} · 状态：{{ u.is_active ? "正常" : "已停用" }}</small>
        </div>
        <div class="actions">
          <el-button v-if="u.role !== 'admin'" @click="toggleActive(u)">
            {{ u.is_active ? "停用账号" : "恢复启用" }}
          </el-button>
        </div>
      </div>
    </section>
  </PageState>
</template>
