# 张嘴（Zhangzui）

面向**港美股与加密货币**的投研与信号生成平台。  
基于 **Python 3.12 + FastAPI + CrewAI 1.15.30 + SQLAlchemy 2 + Alembic + MySQL 8 + Vue 3 + TypeScript + Element Plus** 构建。

> 当前分支 `feat/zhangzui-foundation` 为 **第一阶段（基础框架改造）**：已完成底座升级与旧兼容代码清理；原始 `crew-stock` v0.5.0 代码完整保留在 `main` 分支供随时参照。

## 核心底座能力（Phase 1）

- **升级至 CrewAI 1.15.30 + 无 SQLite 落盘**：`MySQLCrew` 持久化任务输出到 `crew_task_outputs`。
- **Fast / Deep 双通道隔离 Worker**：
  - `fast` 通道：低延迟直调网关（5–10 秒，适合 X 大 V 观点与加密异动快筛）；
  - `deep` 通道：`spawn` 独立子进程隔离执行 CrewAI Flow（2–5 分钟，绝不阻塞快通道）。
- **独立 Collector 定时采集进程**：插件化 `CollectorRegistry`，支持间隔调度、指数退避、静默异常告警与手动立即触发。
- **Fernet 加密多模型中心与 4 能力槽位**：`fast_signal`、`vision_parse`、`deep_research`、`valuation_plan`，全自动记录 Token 与成本估算，支持图文多模态输入与关闭思考模式。
- **多角色邀请制认证（预留 SaaS 演进字段）**：支持 `admin` / `member` / `viewer`、邀请码签发/撤销、账号启停与 `plan_tier` 扩展位。
- **全新 Vue 3 + TypeScript + Element Plus 前端**：支持深浅主题切换、SSE 实时进度流、安全 Markdown 渲染、多格式文档/表格/扫描 PDF 上传与预览、移动端响应式。
- **单容器 4 进程部署**：`supervisord` 托管 `api` + `worker` + `collector` + `nginx`，支持 `VITE_BASE_PATH` 子路径部署（如 `/zhangzui/`）及 `compose.yaml` 可选内网 `rsshub + redis`。

## 本地启动

```bash
uv sync --frozen
uv run python scripts/init_env.py
# 编辑 .env 填入全新 MySQL 8 数据库配置
uv run zhangzui db-upgrade
pnpm --dir web install --frozen-lockfile
uv run python scripts/start.py
```

访问 `http://localhost:5178`，使用 `.env` 中的 `BOOTSTRAP_TOKEN` 初始化管理员，进入「系统设置 → 模型与 4 槽位路由」配置模型后即可发起运行。

## Docker 部署

```bash
docker build --build-arg VITE_BASE_PATH=/zhangzui/ -t zhangzui:0.1.0 .
# 仅启主应用
docker compose up -d
# 连同内网 RSSHub + Redis（供 Phase 2 X 大 V 监听使用）
docker compose --profile rsshub up -d
```

## 验证命令

```bash
uv run ruff check .
uv run pytest
pnpm --dir web test
pnpm --dir web build
```

架构与第二阶段业务接入规划见 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)。
