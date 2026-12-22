import type { RunStatus, UserRole } from "./types";

export const statusLabel: Record<RunStatus, string> = {
  queued: "排队中",
  running: "运行中",
  succeeded: "已完成",
  failed: "失败",
  interrupted: "已中断",
};

export const queueLabel: Record<"fast" | "deep", string> = {
  fast: "FAST 快通道",
  deep: "DEEP 深通道",
};

export const roleLabel: Record<UserRole, string> = {
  admin: "管理员",
  member: "成员",
  viewer: "只读访客",
};

export const terminal = (status: RunStatus) =>
  ["succeeded", "failed", "interrupted"].includes(status);

export const dateTime = (stamp: number | null | undefined) =>
  stamp ? new Date(stamp * 1000).toLocaleString("zh-CN", { hour12: false }) : "—";

export const unknown = (value: number | null | undefined) =>
  value == null ? "未知" : value.toLocaleString();
