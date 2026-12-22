<script setup lang="ts">
import { onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { post } from "../../api/client";
import { refreshAuth, state } from "../../api/state";

const router = useRouter();
const route = useRoute();
const mode = ref<"login" | "register">("login");
const username = ref("");
const password = ref("");
const bootstrap = ref("");
const inviteCode = ref("");
const loading = ref(true);
const busy = ref(false);
const error = ref("");

async function load() {
  loading.value = true;
  error.value = "";
  try {
    await refreshAuth();
  } catch (e) {
    error.value = (e as Error).message;
  } finally {
    loading.value = false;
  }
}
onMounted(load);

async function submit() {
  busy.value = true;
  error.value = "";
  try {
    if (!state.auth.configured) {
      await post("/auth/setup", {
        username: username.value,
        password: password.value,
        bootstrap_token: bootstrap.value,
      });
    } else if (mode.value === "register") {
      await post("/auth/register", {
        username: username.value,
        password: password.value,
        invite_code: inviteCode.value,
      });
    } else {
      await post("/auth/login", {
        username: username.value,
        password: password.value,
      });
    }
    password.value = "";
    bootstrap.value = "";
    inviteCode.value = "";
    await refreshAuth();
    const redirect = String(route.query.redirect || "/");
    await router.push(
      redirect.startsWith("/") && !redirect.startsWith("//") && !redirect.startsWith("/login")
        ? redirect
        : "/",
    );
  } catch (e) {
    error.value = (e as Error).message;
  } finally {
    busy.value = false;
  }
}
</script>
<template>
  <div class="auth-page">
    <section class="auth-story">
      <span class="eyebrow">ZHANGZUI / PHASE 1 FOUNDATION</span>
      <h1>张嘴即得，<br />有据可查。</h1>
      <p>
        面向港美股与加密货币的投研与信号底座。<br />
        快引擎追异动与大 V，深引擎跑财报与证据分层，事前冻结、透明复盘。
      </p>
      <div class="auth-stack">
        FastAPI <span>+</span> Vue 3 <span>+</span> CrewAI 1.15.30 <span>+</span> Dual Queue
      </div>
    </section>
    <section class="auth-form">
      <div class="auth-card">
        <span class="eyebrow">WORKSPACE ACCESS</span>
        <h2>
          {{
            !state.auth.configured
              ? "初始化管理员"
              : mode === "register"
                ? "邀请码注册"
                : "登录张嘴"
          }}
        </h2>
        <p class="muted">
          {{
            !state.auth.configured
              ? "使用服务器 .env 中的初始化凭证（BOOTSTRAP_TOKEN）创建首个管理员。"
              : mode === "register"
                ? "输入管理员生成的邀请码加入小圈子。"
                : "欢迎回来，查看最新研判与运行状态。"
          }}
        </p>
        <p v-if="loading" role="status">正在连接服务器…</p>
        <form v-else @submit.prevent="submit">
          <label for="username">账号</label>
          <el-input
            id="username"
            v-model="username"
            autocomplete="username"
            minlength="3"
            maxlength="80"
            required
          />
          <label for="password">密码</label>
          <el-input
            id="password"
            v-model="password"
            type="password"
            show-password
            :autocomplete="mode === 'login' && state.auth.configured ? 'current-password' : 'new-password'"
            minlength="10"
            maxlength="128"
            required
          />
          <template v-if="!state.auth.configured">
            <label for="bootstrap">初始化凭证（BOOTSTRAP_TOKEN）</label>
            <el-input id="bootstrap" v-model="bootstrap" type="password" autocomplete="off" required />
          </template>
          <template v-else-if="mode === 'register'">
            <label for="invite-code">邀请码</label>
            <el-input
              id="invite-code"
              v-model="inviteCode"
              placeholder="例如：ZZ-XXXXXXXXXX"
              maxlength="40"
              required
            />
          </template>
          <p v-if="error" class="error" role="alert">{{ error }}</p>
          <el-button type="primary" native-type="submit" :loading="busy" class="full-width">
            {{
              !state.auth.configured
                ? "创建管理员并进入"
                : mode === "register"
                  ? "使用邀请码注册"
                  : "登录"
            }}
            →
          </el-button>
          <div v-if="state.auth.configured" class="auth-switch">
            <el-button
              text
              @click="
                mode = mode === 'login' ? 'register' : 'login';
                error = '';
              "
            >
              {{ mode === "login" ? "我有邀请码，去注册" : "已有账号，返回登录" }}
            </el-button>
          </div>
          <el-button v-if="error" text @click="load">重新连接</el-button>
        </form>
        <small class="auth-note">多角色邀请制 · Fernet 加密凭据 · MySQL 8 持久化</small>
      </div>
    </section>
  </div>
</template>
