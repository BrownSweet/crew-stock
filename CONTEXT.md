# 张嘴（Zhangzui）项目上下文

## 定位与边界

- **张嘴（本项目）**：负责公开/自建信源的港美股与加密货币投研分析、结构化信号生成、防幻觉证据溯源、透明成绩单与对外 Webhook/频道推送；**坚决不碰用户私钥、不存实盘交易密钥、不替用户自动实盘下单**。
- **喂饭（`jiami`）**：独立私人交易工作台，通过订阅张嘴输出的 Webhook 信号执行风控与实盘跟单。

## 技术栈与运行链路

- 后端：Python 3.12 + FastAPI + SQLAlchemy 2 + Alembic + MySQL 8 + CrewAI 1.15.30。
- 前端：Vue 3 + TypeScript + Vite 7 + Element Plus + Vitest。
- 运行架构：

```text
浏览器 ──▶ Nginx (8080) ──▶ API (FastAPI + SSE) ──▶ MySQL 8 (唯一状态事实源)
                                                        ▲        ▲
                                                        │        │
                   Worker (fast 线程 ∥ deep spawn 子进程)┘        └ Collector (定时采集与巡检)
```

## 目录边界

- `core/`、`db/`：通用技术基础，禁止写入具体金融业务逻辑。
- `ai/`：统一多模态模型网关、`MySQLCrew`、`WorkflowContext` 注册中心、双通道 Worker 与 Collector 引擎。
- `modules/`：按领域拆分 `models.py` / `service.py` / `router.py`，新增业务表统一走 Alembic 迁移。
- `workflows/`：注册于 `bootstrap.py` 的版本化工作流与采集插件。
- `skills/`：保留的长桥官方只读研究 Skills（供 Phase 2 港美股深研工作流加载）。
