import vue from "@vitejs/plugin-vue";
import { defineConfig, loadEnv } from "vite";

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "VITE_");
  const value = env.VITE_BASE_PATH?.trim() || "/";
  if (!/^(?:\/[A-Za-z0-9_-]+)*\/?$/.test(value) || value === "/healthz/") {
    throw new Error("VITE_BASE_PATH 必须是 / 或 /zhangzui/ 等绝对路径");
  }
  const base = value.endsWith("/") ? value : `${value}/`;
  return {
    base,
    plugins: [vue()],
    server: {
      host: "0.0.0.0",
      proxy: {
        [`${base}api`]: {
          target: env.VITE_API_PROXY_TARGET || "http://127.0.0.1:8896",
          rewrite: (path) => `/${path.slice(base.length)}`,
        },
      },
    },
    test: { environment: "jsdom", include: ["src/**/*.test.ts"] },
  };
});
