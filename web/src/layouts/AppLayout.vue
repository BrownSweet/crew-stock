<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { appUrl, post } from "../api/client";
import { roleLabel } from "../api/format";
import { state } from "../api/state";

const route = useRoute();
const router = useRouter();
const open = ref(false);

function savedTheme() {
  try {
    return localStorage.getItem("zhangzui.theme") === "dark" ? "dark" : "light";
  } catch {
    return "light";
  }
}

const theme = ref(savedTheme());
watch(
  theme,
  (value) => {
    document.documentElement.classList.toggle("dark", value === "dark");
    try {
      localStorage.setItem("zhangzui.theme", value);
    } catch {
      /* ignore */
    }
  },
  { immediate: true },
);
watch(
  () => route.path,
  () => {
    open.value = false;
  },
);

const links = computed(() => {
  const items = [
    { path: "/", label: "工作台", icon: "◫" },
    { path: "/runs", label: "运行队列", icon: "▤" },
    { path: "/collectors", label: "采集调度", icon: "⟳" },
    { path: "/files", label: "文件资料", icon: "▱" },
  ];
  if (state.auth.role === "admin") {
    items.push({ path: "/usage", label: "模型用量", icon: "◷" });
  }
  items.push({ path: "/settings", label: "系统设置", icon: "⚙" });
  return items;
});

const logoutError = ref("");
async function logout() {
  try {
    await post("/auth/logout", {});
    await router.push("/login");
  } catch {
    logoutError.value = "退出失败，请重试";
  }
}
</script>
<template>
  <div class="app-shell" @keydown.esc="open = false">
    <button v-if="open" class="nav-backdrop" aria-label="关闭导航" @click="open = false" />
    <aside class="sidebar" :class="{ open }">
      <router-link to="/" class="brand">
        <img
          :src="
            appUrl(
              state.config.has_icon ? `api/v1/system/icon?v=${state.iconVersion}` : 'brand.svg',
            )
          "
          alt=""
        />
        <span>
          {{ state.config.project_name }}
          <small>ZHANGZUI RESEARCH & SIGNALS</small>
        </span>
      </router-link>
      <div class="nav-caption">基础底座</div>
      <nav aria-label="主导航">
        <router-link
          v-for="link in links"
          :key="link.path"
          :to="link.path"
          :class="{
            active: link.path === '/' ? route.path === '/' : route.path.startsWith(link.path),
          }"
          :aria-current="
            (link.path === '/' ? route.path === '/' : route.path.startsWith(link.path))
              ? 'page'
              : undefined
          "
        >
          <span aria-hidden="true">{{ link.icon }}</span>
          {{ link.label }}
        </router-link>
      </nav>
      <div class="sidebar-foot">
        <span class="version-pill">ZHANGZUI v0.1 · BASE</span>
        <p>快慢双引擎底座已就绪，<br />港美股与加密信号由此生长。</p>
        <small>FastAPI · Vue 3 · CrewAI 1.15.30</small>
      </div>
    </aside>
    <div class="workspace">
      <header class="topbar">
        <div class="topbar-left">
          <button
            class="mobile-toggle"
            aria-label="展开导航"
            :aria-expanded="open"
            @click="open = !open"
          >
            ☰
          </button>
          <span class="breadcrumb">
            {{ state.config.project_name }} <span>/</span>
            <strong>{{ route.meta.title }}</strong>
          </span>
        </div>
        <div class="topbar-actions">
          <label class="sr-only" for="theme">主题</label>
          <select id="theme" v-model="theme" class="theme-select">
            <option value="light">浅色</option>
            <option value="dark">深色</option>
          </select>
          <span class="user-label">
            {{ state.auth.username || "访客" }}
            <em v-if="state.auth.role" class="role-badge">{{ roleLabel[state.auth.role] }}</em>
          </span>
          <button class="text-button" @click="logout">退出</button>
        </div>
      </header>
      <main>
        <p v-if="logoutError" class="error" role="alert">{{ logoutError }}</p>
        <slot />
      </main>
      <footer class="workspace-footer">
        {{ state.config.project_name }} <span>{{ state.config.subtitle }}</span>
      </footer>
    </div>
  </div>
</template>
