<script setup lang="ts">
import { ref } from "vue";
import { useRouter } from "vue-router";
import { put } from "../../api/client";

const router = useRouter();
const current = ref("");
const password = ref("");
const confirm = ref("");
const error = ref("");
const busy = ref(false);

async function save() {
  error.value = "";
  if (password.value !== confirm.value) {
    error.value = "两次新密码不一致";
    return;
  }
  busy.value = true;
  try {
    await put("/auth/password", { current_password: current.value, new_password: password.value });
    current.value = "";
    password.value = "";
    confirm.value = "";
    await router.push("/login");
  } catch (e) {
    error.value = (e as Error).message;
  } finally {
    busy.value = false;
  }
}
</script>
<template>
  <form class="panel editor-form compact-form" @submit.prevent="save">
    <h2>修改密码</h2>
    <p class="muted">修改后当前账号的所有登录会话立即失效，需要重新登录。</p>
    <label for="current-password">当前密码</label>
    <el-input id="current-password" v-model="current" type="password" autocomplete="current-password" required />
    <label for="new-password">新密码</label>
    <el-input
      id="new-password"
      v-model="password"
      type="password"
      autocomplete="new-password"
      minlength="10"
      maxlength="128"
      required
    />
    <label for="confirm-password">确认新密码</label>
    <el-input
      id="confirm-password"
      v-model="confirm"
      type="password"
      autocomplete="new-password"
      minlength="10"
      maxlength="128"
      required
    />
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <div>
      <el-button type="primary" native-type="submit" :loading="busy">更新密码</el-button>
    </div>
  </form>
</template>
