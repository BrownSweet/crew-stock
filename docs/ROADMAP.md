# 张嘴（Zhangzui）演进与 4 周 MVP 落地路线图

> **文档状态**：已确认实施路线（当前处于 Phase 1 完成态，等待开启 Phase 2 业务开发）  
> **当前基线**：分支 `feat/zhangzui-foundation` · Commit `dd6ece0`（`main` 分支 `fea55b9` 保留原 `crew-stock` v0.5.0 参照）  
> **配套文档**：[`PRODUCT_POSITIONING.md`](./PRODUCT_POSITIONING.md) · [`PRD_MVP.md`](./PRD_MVP.md) · [`ARCHITECTURE.md`](./ARCHITECTURE.md) · [`张嘴（Zhangzui）-产品定位与架构全景.xmind`](../张嘴（Zhangzui）-产品定位与架构全景.xmind)

---

## 里程碑全景总览

```mermaid
flowchart LR
    P1["Phase 1（已完成）\n第 1 周：基础框架与双通道底座\nCommit dd6ece0"]
    P2A["Phase 2A（待启动）\n第 2 周：快引擎 + 标的池 + 推送闭环"]
    P2B["Phase 2B（待启动）\n第 3 周：慢引擎注入 crew-stock 精华"]
    P2C["Phase 2C（待启动）\n第 4 周：透明成绩单 + 4 大前台页 + 内测"]
    P3["Phase 3（第 2–3 个月）\n小圈子真实行情验证 & 付费频道试水"]
    P4["Phase 4（商业化演进）\n商用合规数据源 + 多用户 SaaS + Pro 模块"]

    P1 --> P2A --> P2B --> P2C --> P3 --> P4
```

---

## Phase 1：基础框架与双通道底座（✅ 已完成 · 第 1 周）

**核心目标**：以 `crew-stock` 仓库原地建分支，吸收 `crewai-base` 的现代工程能力并完成 5 项定向升级，彻底清除旧 JSON 单表兼容与原生 JS 前端。

| 交付项 | 完成状态 | 验证依据 |
|---|---|---|
| 依赖与包骨架升级为 `zhangzui` + `CrewAI 1.15.30` | ✅ 已完成 | `uv run zhangzui --help` 正常 |
| 全新 **14 张** MySQL 8 规范表 + Alembic `0001` 基线 | ✅ 已完成 | `0001` `upgrade/downgrade` 14 表与 ORM 100% 一致 |
| 多模态模型网关 + 4 能力槽位 + Fernet 加密 + 用量落库 | ✅ 已完成 | `test_models_and_provider.py` 通过 |
| `fast` ∥ `deep`（`spawn` 子进程 + `MySQLCrew` 零 SQLite）双通道 Worker | ✅ 已完成 | `test_runs_dual_queue.py` 通过 |
| 独立 `collector` 调度引擎 + 静默断流告警 `alert_active` | ✅ 已完成 | `test_collector.py` 通过 |
| 多角色邀请制认证（`admin`/`member`/`viewer` + `plan_tier` 预留） | ✅ 已完成 | `test_auth_and_invites.py` 通过 |
| 全新 Vue 3 + TypeScript + Element Plus 后台底座 | ✅ 已完成 | `pnpm --dir web test` 2/2、`pnpm --dir web build` 零错误 |
| 单容器 4 进程 `supervisord` + `compose.yaml`（含 `--profile rsshub`） | ✅ 已完成 | `test_files_and_deployment.py` 通过；`ruff` / `pytest` 8/8 通过 |

> **Phase 1 待上线前实网核验项**：真实 MySQL 8 执行 `zhangzui db-upgrade`、Docker 镜像构建冒烟、实网 LLM 联调。

---

## Phase 2：应用业务适配与 MVP 1.0 闭环（🔜 下一步 · 第 2–4 周）

按业务依赖拆分为 **6 个可独立验收的模块里程碑（B1–B6）**，严格不改动 `core/` 通用层，所有新表走增量 Alembic 迁移：

### 第 2 周（Phase 2A）：标的池 + 快引擎先跑通 + 对接 `jiami`
- **B1 · 统一多市场标的池（`modules/universe`）**
  - 建表 `entities`、`instruments`（支持美股 / 港股 / 加密 / 币股联动双映射及中英文别名归一化）；
  - 预置首批 **20–30 个核心标的**（AI/科技美股龙头 + 港股核心科技 + 加密主流）。
- **B2-Fast · 快信源采集与证据库（`modules/sources` + `CollectorRegistry`）**
  - 建表 `data_sources`、`evidence_items`（SHA-256 原始内容寻址 `blobs/` + 差异 `diff_json` + `fact`/`opinion`/`market_data` 分层）；
  - 落地 **`rsshub_x`** 采集器：对接同机内网 `RSSHub + Redis`（X List 聚合防封）+ `tweet_id` 水位去重 + 静默空包告警 + `fxtwitter` 长文补抓 + 图片下载；
  - 落地 **`crypto_market`** 采集器：Bitget / Binance 公开 K 线、资金费率、OI、多空比 + 纯 Python 技术指标与异动触发。
- **B3-Fast & B4 · 快引擎工作流与统一「张嘴信号卡」（`modules/research` + `modules/signals`）**
  - 在 `bootstrap.py` 注册 `fast_kol_extract` 与 `fast_crypto_scan`（跑在 `fast` 队列，5–10 秒出卡）；
  - 建表 `signals`（方向、3 句核心依据、参考区间、失效红线、反方风险、逐字原文、24h 多源共振分）。
- **B6-Core · 签名 Webhook 与首期推送（`modules/delivery`）**
  - 建表 `user_watchlists`、`delivery_channels`、`delivery_logs`；
  - 打通 **HMAC-SHA256 签名 Webhook** 直连 `jiami` 喂饭工作台 + Telegram 频道卡片推送，让首批信号在真行情中先跑起来。

### 第 3 周（Phase 2B）：慢引擎注入 `crew-stock` 精华
- **B2-Deep · 港美股基本面采集器（`longbridge_fundamentals` + `sec_edgar`）**
  - 从 `main` 分支精准移植长桥 CLI 18 项只读白名单采集、`Decimal` 跨次差异对比与财报/公告自动发现；
  - 接入免费 **SEC EDGAR**（10-K / 10-Q / 8-K）补齐美股英文原始披露；
  - 联动已有 `modules/files` 的扫描 PDF 页渲染能力，支持用户上传研报/电话会纪要直接入证据池。
- **B3-Deep · 港美股深度研究与防幻觉估值工作流（`deep_equity_research`）**
  - 建表 `entity_profiles`（标的当前最新基本面摘要、估值区间、核心逻辑与历史版本）；
  - 移植并重构 `check_evidence` 逐字原句校验、`source_field_issues` 口径防幻觉拦截、以及 `EPS × PE` 情景估值与盈亏比 ≥ 2 硬门槛；
  - 注册进 `bootstrap.py` 跑在 `deep` 队列（加载 `skills/` 长桥 4 官方技能），自动更新标的档案并产出「财报红绿灯 / 估值区间 / 逻辑证伪」信号卡（支持管理员事后批注/纠错，去掉旧版强阻塞人工审批）。

### 第 4 周（Phase 2C）：透明成绩单 + 4 大前台页 + 小圈子内测
- **B5 · 事前冻结与自动成绩单（`modules/scorecard`）**
  - 建表 `signal_snapshots`（发布瞬间不可变冻结价与条件）与 `signal_outcomes`（自动结算表）；
  - 在 `collector` 注册成绩单定时结算插件：自动按真实行情结算加密 `1h/4h/24h` 与港美股 `1d/5d/20d` 的涨跌幅、胜率、MFE/MAE，错单永不删除。
- **B6-UI · 4 大极简前台页面 + H5 适配**
  - 落地前台导航与 4 个核心页面：**张嘴信号流（首页）**、**标的研判页**、**透明成绩单**、**信源与推送**；
  - 原 Phase 1 底座运维页收拢至「后台管理」，按角色（`admin`/`member`/`viewer`）分权展示；
  - 实机部署到 `/zhangzui/` + 内网 `rsshub`，签发首批邀请码给 10–30 人种子小圈子试跑 1 个月。

---

## Phase 3：真实行情验证与零重开发试水收费（第 2–3 个月）

- **产品打磨**：基于 1–2 个月真实成绩单与小圈子高频反馈，淘汰高噪声信源、调优共振权重与 10 秒卡片信息密度。
- **商业化最小验证（不急着写重型支付/多租户）**：
  - 将「张嘴」产出的结构化信号卡与财报快评，通过 **私密 Telegram 付费频道 / Discord 付费角色 / Whop** 面向 30–100 名早期付费用户试水；
  - 用真实续费数据验证核心付费驱动点（美股财报快评 vs X 大 V 共振 vs 加密异动）及合理定价。

---

## Phase 4：多用户 SaaS 与进阶 Pro/VIP 模块（商业化放量期）

当 Phase 3 沉淀出 **3–6 个月不可篡改公开成绩单** 与明确续费模型后启动：

1. **商用合规数据源无缝切换**：通过既有的 Source Adapter 抽象，将 RSSHub 小号与个人长桥授权替换为合规商用数据源（合规 X API + 商用美股财报/延迟行情 API 如 FMP / Polygon / EODHD），核心研判与信号层零重写；
2. **多用户订阅与算力风控**：启用用户表已预留的 `plan_tier`（`free` / `pro` / `vip`）与 `plan_expires_at`，对接海外收款（Stripe / Lemon Squeezy / Paddle），实行「公共标的池全站共享 + 个人自定义深研按 Credits 配额计费」；
3. **回归进阶重度模块（作为 Pro/VIP 差异化权益）**：按需从 `main` 分支重新引入并现代化升级 6 因子供应链传导图、商业合同履约台账、行业横向对比批处理；探索 TradingView 点位联动、更多公开市场覆盖（如 A 股观察 / 预测市场指标）。
