export type UserRole = "admin" | "member" | "viewer";
export type PlanTier = "free" | "pro" | "vip";

export interface UserInfo {
  id: string;
  username: string;
  role: UserRole;
  is_active: boolean;
  plan_tier: PlanTier;
  plan_expires_at: number | null;
  created_at: number;
}

export interface InviteItem {
  code: string;
  role: "member" | "viewer";
  max_uses: number;
  used_count: number;
  expires_at: number | null;
  revoked: boolean;
  note: string;
  created_at: number;
}

export interface Auth {
  configured: boolean;
  authenticated: boolean;
  username: string | null;
  role: UserRole | null;
  user: UserInfo | null;
}

export interface SystemConfig {
  project_name: string;
  subtitle: string;
  has_icon: boolean;
}

export interface PurposeSpec {
  id: string;
  name: string;
  description: string;
  requires_vision: boolean;
  recommended_queue: "fast" | "deep";
}

export interface Workflow {
  id: string;
  version: string;
  name: string;
  description: string;
  purpose: string;
  extra_purposes: string[];
  queue: "fast" | "deep";
  accepts_images: boolean;
}

export interface ModelProfile {
  id: string;
  name: string;
  base_url: string;
  model: string;
  has_key: boolean;
  timeout_seconds: number;
  default_max_tokens: number;
  supports_vision: boolean;
  disable_thinking: boolean;
  input_price: number | null;
  output_price: number | null;
}

export interface FileItem {
  id: string;
  filename: string;
  kind: string;
  content_type: string;
  sha256: string;
  size_bytes: number;
  page_count: number | null;
  has_text: boolean;
  created_at: number;
}

export type RunStatus = "queued" | "running" | "succeeded" | "failed" | "interrupted";

export interface Run {
  id: string;
  queue: "fast" | "deep";
  title: string;
  workflow_id: string;
  workflow_version: string;
  status: RunStatus;
  retry_of: string | null;
  created_by: string | null;
  created_at: number;
  started_at: number | null;
  finished_at: number | null;
  error: string | null;
  model_snapshot: ModelProfile;
  input_payload?: {
    text: string;
    files: { id: string; filename: string; kind?: string }[];
    image_files?: { id: string; filename: string }[];
    params?: Record<string, unknown>;
  };
  result?: Record<string, unknown> | null;
  markdown?: string | null;
}

export interface Progress {
  id: number;
  kind: string;
  message: string;
  created_at: number;
}

export interface WorkerLane {
  name: string;
  alive: boolean;
  status: string;
  heartbeat_at: number | null;
  active_task_id: string | null;
  detail: string | null;
}

export interface WorkersSnapshot {
  lanes: Record<string, WorkerLane>;
  worker_alive: boolean;
  collector_alive: boolean;
}

export interface Usage {
  id: string;
  run_id: string | null;
  model: string;
  purpose: string;
  status: string;
  input_tokens: number | null;
  output_tokens: number | null;
  estimated_cost: number | null;
  currency: string;
  duration_ms: number;
  created_at: number;
}

export interface UsageReport {
  items: Usage[];
  total_calls: number;
  known_cost: number | null;
  unknown_cost_calls: number;
  currency: string;
}

export interface CollectorType {
  type: string;
  name: string;
  description: string;
  default_interval_seconds: number;
}

export interface CollectorJob {
  id: string;
  name: string;
  collector_type: string;
  enabled: boolean;
  interval_seconds: number;
  config_json: Record<string, unknown>;
  next_run_at: number | null;
  last_run_at: number | null;
  last_status: string;
  last_message: string | null;
  consecutive_failures: number;
  alert_active: boolean;
  created_at: number;
  updated_at: number;
}
