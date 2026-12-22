<script setup lang="ts">
import { ref } from "vue";
import { state } from "../../api/state";
import MemberSettings from "./MemberSettings.vue";
import ModelSettings from "./ModelSettings.vue";
import PasswordSettings from "./PasswordSettings.vue";
import SystemSettings from "./SystemSettings.vue";

const tab = ref(state.auth.role === "admin" ? "models" : "password");
</script>
<template>
  <div class="page-heading">
    <div>
      <span class="eyebrow">WORKSPACE SETTINGS</span>
      <h1>系统设置</h1>
      <p>管理多模型能力槽位、小圈子邀请码与成员权限、项目品牌外观及个人密码。</p>
    </div>
  </div>
  <el-tabs v-model="tab">
    <el-tab-pane v-if="state.auth.role === 'admin'" label="模型与 4 槽位路由" name="models">
      <ModelSettings />
    </el-tab-pane>
    <el-tab-pane v-if="state.auth.role === 'admin'" label="成员与邀请码" name="members" lazy>
      <MemberSettings />
    </el-tab-pane>
    <el-tab-pane v-if="state.auth.role === 'admin'" label="系统外观" name="system" lazy>
      <SystemSettings />
    </el-tab-pane>
    <el-tab-pane label="账户安全" name="password" lazy>
      <PasswordSettings />
    </el-tab-pane>
  </el-tabs>
</template>
