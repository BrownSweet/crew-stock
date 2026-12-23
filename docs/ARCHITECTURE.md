# 张嘴（Zhangzui）架构蓝图：Phase 1 底座与 Phase 2 业务适配

> **配套文档**：
> - 产品定位与红线：[`docs/PRODUCT_POSITIONING.md`](./PRODUCT_POSITIONING.md)
> - MVP 1.0 需求规格：[`docs/PRD_MVP.md`](./PRD_MVP.md)
> - 4 周演进路线图：[`docs/ROADMAP.md`](./ROADMAP.md)
> - 思维导图全景：[`张嘴（Zhangzui）-产品定位与架构全景.xmind`](../张嘴（Zhangzui）-产品定位与架构全景.xmind)

---

## 1. 整体系统架构图

```mermaid
flowchart TB
    subgraph Sources["数据采集层（可插拔 Source Adapter）"]
        S1["X 大 V 适配器\n内网 RSSHub (X List)\n+ fxtwitter 长文补抓\n（商业化无缝换商用 X API）"]
        S2["港美股基本面适配器\n长桥 CLI 18 项只读\n+ SEC EDGAR 10-K/10-Q/8-K\n（商业化无缝换 FMP/Polygon）"]
        S3["加密市场适配器\nBitget / Binance 公开行情\nK 线 / 费率 / OI / 多空比"]
    end

    C["Collector 常驻进程（定时轮询）\nSHA-256 blobs 去重 / L0 降噪 / 水位去重 / 静默断流告警"]

    S1 --> C
    S2 --> C
    S3 --> C

    subgraph Workers["双通道隔离 Worker（SKIP LOCKED 认领）"]
        W1["fast 队列 · 快引擎（5–10s）\n直调 ai/provider.py 多模态网关\n槽位: fast_signal / vision_parse\n输出: 大 V 观点 / 加密异动 / 共振"]
        W2["deep 队列 · 慢引擎（2–5m）\nspawn 子进程 + CrewAI 1.15.30 Flow\n槽位: deep_research / valuation_plan\n长桥 4 Skills + 防幻觉校验 + EPS×PE"]
    end

    C -- "高实时事件（X / 加密异动）" --> W1
    C -- "财报 / 公告 / 定时深研 / 上传研报" --> W2

    SIG["统一「张嘴信号卡」中心（modules/signals）\n10 秒可读首屏 4 要素 · 逐字原文下钻 · 24h 多源共振合并"]

    W1 --> SIG
    W2 --> SIG

    SC["透明成绩单（modules/scorecard）\n发布瞬间冻结事前快照（不可删改）\n加密 1h/4h/24h · 港美股 1d/5d/20d\n自动结算胜率 / 平均收益 / MFE / MAE"]
    DL["对外喂饭推送（modules/delivery）\nHMAC 签名 Webhook → jiami 实盘工作台\nTG 频道 / Discord 卡片 / Web & H5"]

    SIG --> SC
    SIG --> DL
```

---

## 2. Phase 1（已完成 · Commit `dd6ece0`）—— 基础框架清单

以 `crew-stock` 为原地基线分支 `feat/zhangzui-foundation`，完整吸收 `crewai-base` 现代底座并完成 5 项定向升级（`collector` 进程、`fast`/`deep` 双队列、`WorkflowContext`、多模态网关、多角色邀请认证），彻底清除旧单表 JSON 与旧原生 JS 前端：

| 层级 | 模块 / 文件 | 职责与能力 |
|---|---|---|
| 核心与配置 | `src/zhangzui/core/` | `pydantic-settings` 强校验、Fernet 密钥加密、Argon2 密码哈希、JSON 结构化日志 |
| 数据库与迁移 | `src/zhangzui/db/`、`alembic/versions/0001_*` | 全新 **14 张**规范关系表（零旧库兼容包袱），MySQL 8 为唯一生产事实源，离线单测使用 SQLite 内存库 |
| 多模态模型中心 | `src/zhangzui/ai/provider.py`、`ai/purposes.py`、`modules/models/`、`modules/usage/` | 任意 OpenAI 兼容商、Fernet 加密密钥、4 能力槽位（`fast_signal`/`vision_parse`/`deep_research`/`valuation_plan`）、视觉消息、DeepSeek 关闭思考模式、容错 JSON 抽取与 Token 成本核算 |
| 双通道执行引擎 | `src/zhangzui/ai/worker.py`、`ai/crew_storage.py`、`ai/registry.py` | `fast` 低延迟直调通道 ∥ `deep` `spawn` 子进程隔离 CrewAI `1.15.30`（`MySQLCrew` 零 SQLite 写入）+ `SKIP LOCKED` + SSE 实时进度 |
| 定时采集引擎 | `src/zhangzui/ai/collector.py`、`modules/collector/` | 独立进程租约、`CollectorRegistry` 插件机制、指数退避、静默断流 `alert_active` 告警与手动触发 |
| 多角色邀请认证 | `src/zhangzui/modules/auth/` | `admin` / `member` / `viewer` 角色、邀请码签发/撤销、账号启停、预留 `plan_tier` 与 `plan_expires_at` 字段 |
| 文件资料库 | `src/zhangzui/modules/files/` | TXT/MD/CSV/JSON/HTML/PDF（支持扫描件 + `pypdfium2` 页渲染）/DOCX/XLSX/图片 + SHA-256 去重指纹 |
| 前端与部署 | `web/`、`Dockerfile`、`docker/`、`compose.yaml` | Vue 3 + TS + Element Plus + 4 进程 `supervisord`（`api`/`worker`/`collector`/`nginx`）+ `VITE_BASE_PATH` 子路径 + 可选内网 `rsshub + redis` |

### Phase 1 既有 14 张规范数据库表清单
- **认证与角色（3）**：`users`、`user_sessions`、`invite_codes`
- **系统与健康（2）**：`system_config`、`worker_state`（独立追踪 `worker_fast` / `worker_deep` / `collector`）
- **模型与用量（4）**：`model_secrets`、`model_profiles`、`model_bindings`、`model_usage`
- **文件与运行（4）**：`files`、`runs`（含 `queue` 索引）、`run_events`、`crew_task_outputs`
- **采集调度（1）**：`collector_jobs`

---

## 3. Phase 2（下一步业务适配接入点）

严格遵循目录边界（不向 `core/`、`db/` 耦合具体金融业务），在 `src/zhangzui/modules/` 与 `src/zhangzui/workflows/` 中直接插拔 **6 个业务模块**，并在 `src/zhangzui/bootstrap.py` 显式注册工作流与采集器：

| 业务模块 | 规划数据表（增量 Alembic 迁移） | 核心职责与 SaaS 扩展位 |
|---|---|---|
| **`modules/universe`** | `entities`、`instruments` | 统一多市场标的池（美股 `NVDA.US` / 港股 `700.HK` / 加密 `BTCUSDT` / 同主体币股双映射与别名归一化）；**全站公共表** |
| **`modules/sources`** | `data_sources`、`evidence_items` | 管理可插拔采集插件（`rsshub_x` / `longbridge_fundamentals` / `sec_edgar` / `crypto_market`）与不可变 SHA-256 证据库（`fact`/`opinion`/`market_data` + `diff_json`）；**全站公共表** |
| **`modules/research`** | `entity_profiles` | 注册 `fast_kol_extract`、`fast_crypto_scan`、`deep_equity_research` 3 个版本化工作流；融合 `crew-stock` `check_evidence`、`source_field_issues`、`EPS×PE` 与 `skills/` 长桥 4 技能；**全站公共表** |
| **`modules/signals`** | `signals` | 统一「张嘴信号卡」（方向、3 句依据、参考区间、失效红线、反方风险、逐字原文引用、24h 多源共振分、管理员事后批注）；**全站公共表** |
| **`modules/scorecard`** | `signal_snapshots`、`signal_outcomes` | 发布瞬间不可变事前快照 + `collector` 自动按真实行情结算 `1h/4h/24h`（加密）与 `1d/5d/20d`（港美股）胜率、平均收益、MFE/MAE；**全站公共表** |
| **`modules/delivery`** | `user_watchlists`、`delivery_channels`、`delivery_logs` | 个人自选池、HMAC 签名 Webhook（对接 `jiami` 喂饭工作台）与 TG 频道 / Discord 推送（含重试与审计日志）；**按 `user_id` 隔离，天然适配多用户 SaaS** |

---

## 4. 关键架构红线（所有阶段必须坚守）

1. **零实盘密钥、零自动下单**：本仓库绝不引入券商/交易所下单接口或托管用户交易私钥；实盘执行由独立系统（如 `jiami`）订阅 Webhook 完成。
2. **MySQL 8 唯一事实源**：所有新增业务表必须走 SQLAlchemy 2 + Alembic 迁移，严禁重新引入旧版单表 JSON 或 SQLite 运行时回退。
3. **事实与推测强隔离**：程序层负责去重、哈希、差异、`Decimal` 运算、逐字原文校验与字段口径校验；LLM 输出必须经 Pydantic 强校验，严禁将未核实资料升级为已核实事实。
4. **公私表物理拆分 + Adapter 解耦**：一份 AI 算力服务全站公共标的与信号池，用户个性化数据挂 `user_id`；所有外部信源通过标准采集插件接入，保证未来无缝切换商用合规 API。
