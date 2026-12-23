# 张嘴（Zhangzui）

面向 **港美股与加密货币** 的 **AI 投研证据聚合与结构化信号生成平台**。  
基于 **Python 3.12 + FastAPI + CrewAI 1.15.30 + SQLAlchemy 2 + Alembic + MySQL 8 + Vue 3 + TypeScript + Element Plus** 构建。

> **一句话定位**：**后台极硬（防幻觉证据链 + 确定性估值校验），前台极傻瓜（10 秒可读信号卡 + 不可篡改透明成绩单）** 的跨市场事件驱动投研与信号引擎。  
> **当前进度**：分支 `feat/zhangzui-foundation` 已完成 **Phase 1（基础框架改造，`dd6ece0`）** 与 **产品定位及业务规格文档沉淀**；原 `crew-stock` v0.5.0 代码完整保留在 `main` 分支（`fea55b9`）供随时参照。

---

## 产品定位与生态分工

- **解决什么痛点**：打破「纯研究工具太重没爽感」与「纯喊单像黑盒没底气」的割裂，用后台防幻觉证据链做苦活累活，前台以 10 秒可读的统一信号卡主动喂饭，支持一键侧滑「查依据」下钻原文与反方风险。
- **双速驱动 & 黄金切口**：加密货币走 `fast` 快引擎（5–10 秒出卡），港美股走 `deep` 慢引擎（2–5 分钟 CrewAI 深研 + `EPS×PE` 估值约束），聚焦 **AI/科技美股龙头 + 币股联动标的**（如 `NVDA` / `TSLA` / `MSTR` / `COIN` / `PLTR` / `MU`）。
- **严格边界**：**张嘴**仅消费公开/合规/自建信源、**坚决不碰用户私钥、不存实盘交易密钥、不替用户自动下单**；实盘执行由独立的私人工作台 **「喂饭（`jiami`）」** 通过签名 Webhook 消费张嘴信号完成。
- **演进战略（轻启动、留后门）**：首期走「自用 + 邀请制小圈子」快速跑出不可篡改的真实行情成绩单，架构上预埋 **Source Adapter 采集抽象**、**公共信号池与个人表（`user_id`/`plan_tier`）分离** 与 **合规表达边界**，未来零返工平滑演进为出海多用户 SaaS。

## 核心文档与思维导图索引

| 文档 / 资产 | 用途与覆盖范围 |
|---|---|
| [张嘴（Zhangzui）-产品定位与架构全景.xmind](张嘴（Zhangzui）-产品定位与架构全景.xmind) | **三画布思维导图全景**：① 产品定位总览 ② 技术融合与六大业务模块 ③ 小圈子 vs SaaS 决策对照 |
| [docs/PRODUCT_POSITIONING.md](docs/PRODUCT_POSITIONING.md) | **产品定位与战略蓝图（单一真相源）**：定位、护城河、双引擎策略、生态边界、合规与数据源红线、商业化三步走、不做清单 |
| [docs/PRD_MVP.md](docs/PRD_MVP.md) | **MVP 1.0 产品需求规格**：20–30 标的池、旧模块取舍决议、6 大业务域规格、统一信号卡、透明成绩单、4 大前台页与验收标准 |
| [docs/ROADMAP.md](docs/ROADMAP.md) | **4 周 MVP 与商业化路线图**：Phase 1 验收汇总 → Phase 2（B1–B6 业务适配）→ Phase 3 试水收费 → Phase 4 SaaS 放量 |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | **技术架构蓝图**：全链路架构图、Phase 1 14 张规范表与底座能力、Phase 2 六大业务域表结构规划与架构红线 |
| [CONTEXT.md](CONTEXT.md) · [AGENTS.md](AGENTS.md) | 项目上下文真相、目录边界与 AI 协同开发红线 |

---

## 核心底座能力（Phase 1 已完成）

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
