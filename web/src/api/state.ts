import { reactive } from "vue";
import type { Auth, SystemConfig } from "./types";
import { appUrl, request } from "./client";

export const state = reactive<{
  auth: Auth;
  config: SystemConfig;
  iconVersion: number;
}>({
  auth: { configured: true, authenticated: false, username: null, role: null, user: null },
  config: {
    project_name: "张嘴",
    subtitle: "港美股与加密货币投研及信号引擎",
    has_icon: false,
  },
  iconVersion: 0,
});

export async function refreshAuth() {
  state.auth = await request<Auth>("/auth/status");
  return state.auth;
}

export async function refreshConfig() {
  state.config = await request<SystemConfig>("/system/config");
  state.iconVersion = Date.now();
  document.title = state.config.project_name;
  const favicon = document.querySelector<HTMLLinkElement>("link[rel=icon]");
  if (favicon) {
    favicon.href = appUrl(
      state.config.has_icon ? `api/v1/system/icon?v=${Date.now()}` : "brand.svg",
    );
  }
}
