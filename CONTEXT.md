# 张嘴（Zhangzui）项目上下文

> 本文件是开发者与多 AI Agent 协作时的核心上下文基线。完整产品定位、需求规格与演进节奏请查阅：
> - 思维导图全景：[`张嘴（Zhangzui）-产品定位与架构全景.xmind`](张嘴（Zhangzui）-产品定位与架构全景.xmind)
> - 产品定位总纲：[`docs/PRODUCT_POSITIONING.md`](docs/PRODUCT_POSITIONING.md)
> - MVP 需求规格：[`docs/PRD_MVP.md`](docs/PRD_MVP.md)
> - 演进路线图：[`docs/ROADMAP.md`](docs/ROADMAP.md)
> - 技术架构蓝图：[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)

## 产品定位与生态边界

- **张嘴（本项目，`/zhangzui/`）**：面向**港美股与加密货币**的 **AI 投研证据聚合与结构化信号生成平台**（后台极硬：防幻觉证据链 + 确定性估值校验；前台极傻瓜：10 秒可读信号卡 + 不可篡改事前冻结成绩单）。
  - 仅消费**公开 / 合规 / 自建信源**（X 精选大 V List、长桥只读基本面、SEC EDGAR、交易所公开行情、用户上传研报），**绝不搬运他人私密付费 Telegram 群**；
  - **坚决不碰用户私钥、不存实盘交易密钥、不替用户自动实盘下单**；
  - 产品定性为「AI 投研证据聚合与量化条件/事件提醒软件」，必须明确区分事实/观点/情绪并附原文引用与失效红线，严禁“稳赚/带单/保底”等违规荐股表述。
- **喂饭（`jiami`，`/jiami/`）**：独立私人交易执行与免翻墙 Telegram 看群工作台，托管个人实盘密钥，通过订阅张嘴输出的 HMAC 签名 Webhook 信号执行风控与实盘跟单（张嘴的 0 号实盘检验消费端）。
- **`crewai-base` / 旧 `crew-stock`（`main` 分支）**：`crewai-base` 保持纯净工程模板不动；旧 `crew-stock` v0.5.0 完整保留在 `main` 分支（`fea55b9`）作为历史档案与防幻觉/长桥采集抽取参照，当前分支 `feat/zhangzui-foundation` 不兼容旧 JSON 单表、旧 SQLite 或旧原生 JS 前端。

## 商业化演进与三大架构伏笔

采用 **「轻启动、留后门」** 战略：首期走「自用 + 邀请制小圈子」（第 1 月跑通闭环与成绩单 → 第 2–3 月以付费频道/社群低成本验证续费意愿 → 沉淀 3–6 个月成绩单后出海升级多用户 SaaS）。所有 Phase 2 开发必须坚守三大架构伏笔：

1. **Source Adapter 采集抽象**：RSSHub（小号池）与个人长桥 CLI 仅限自用与受控小圈子内测；所有信源封装为标准 `CollectorSpec` 插件，未来商业化可无缝替换为合规商用 API，下游零重写。
2. **公私表物理拆分**：标的、证据、研报、信号卡、成绩单**全站共享**（一份 AI 算力服务所有人）；个人自选池、推送渠道与偏好按 `user_id` 隔离（`users` 表已预留 `role` / `plan_tier` / `plan_expires_at`）。
3. **证据与合规一等公民**：所有关键结论保留 SHA-256 证据引用、逐字摘录校验、字段口径防幻觉检查与逻辑失效条件，事前成绩单快照不可篡改、错单永不删除。

## 技术栈与运行链路

- 后端：Python 3.12 + FastAPI + SQLAlchemy 2 + Alembic + MySQL 8 + CrewAI `1.15.30`（`MySQLCrew` 零 SQLite 落盘）。
- 前端：Vue 3 + TypeScript + Vite 7 + Element Plus + Vitest（前台适配移动端 H5）。
- 运行架构：

```text
浏览器 ──▶ Nginx (8080) ──▶ API (FastAPI + SSE) ──▶ MySQL 8 (唯一状态事实源)
                                                        ▲        ▲
                                                        │        │
                   Worker (fast 线程 ∥ deep spawn 子进程)┘        └ Collector (定时采集与巡检)
```

## 目录边界

- `core/`、`db/`：通用技术基础，禁止写入具体金融业务逻辑。
- `ai/`：统一多模态模型网关（4 能力槽位）、`MySQLCrew`、`WorkflowContext` 注册中心、双通道 Worker 与 Collector 引擎。
- `modules/`：按领域拆分 `models.py` / `service.py` / `router.py`，新增业务表统一走 Alembic 迁移（Phase 2 扩展：`universe` / `sources` / `research` / `signals` / `scorecard` / `delivery`）。
- `workflows/`：注册于 `bootstrap.py` 的版本化工作流与采集插件。
- `skills/`：保留的长桥官方只读研究 Skills（供 Phase 2 港美股深研工作流加载）。
