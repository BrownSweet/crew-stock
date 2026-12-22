import { createRouter, createWebHistory } from "vue-router";
import { refreshAuth } from "./api/state";

export const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: "/login",
      component: () => import("./modules/auth/LoginView.vue"),
      meta: { title: "登录" },
    },
    {
      path: "/",
      component: () => import("./modules/runs/DashboardView.vue"),
      meta: { title: "工作台" },
    },
    {
      path: "/runs",
      component: () => import("./modules/runs/RunListView.vue"),
      meta: { title: "运行队列" },
    },
    {
      path: "/runs/new",
      component: () => import("./modules/runs/NewRunView.vue"),
      meta: { title: "创建运行" },
    },
    {
      path: "/runs/:id",
      component: () => import("./modules/runs/RunDetailView.vue"),
      meta: { title: "运行详情" },
    },
    {
      path: "/collectors",
      component: () => import("./modules/collector/CollectorView.vue"),
      meta: { title: "采集调度" },
    },
    {
      path: "/files",
      component: () => import("./modules/files/FilesView.vue"),
      meta: { title: "文件资料" },
    },
    {
      path: "/usage",
      component: () => import("./modules/usage/UsageView.vue"),
      meta: { title: "模型用量", adminOnly: true },
    },
    {
      path: "/settings",
      component: () => import("./modules/settings/SettingsView.vue"),
      meta: { title: "系统设置" },
    },
    {
      path: "/:pathMatch(.*)*",
      component: () => import("./components/NotFound.vue"),
      meta: { title: "页面不存在" },
    },
  ],
});

router.beforeEach(async (to) => {
  try {
    const auth = await refreshAuth();
    if (!auth.authenticated && to.path !== "/login") {
      return { path: "/login", query: { redirect: to.fullPath } };
    }
    if (auth.authenticated && to.path === "/login") {
      return "/";
    }
    if (to.meta.adminOnly && auth.role !== "admin") {
      return "/";
    }
  } catch {
    if (to.path !== "/login") return "/login";
  }
});

window.addEventListener("auth-expired", () => {
  if (router.currentRoute.value.path !== "/login") {
    void router.push("/login");
  }
});
