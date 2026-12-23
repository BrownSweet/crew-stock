# 张嘴（Zhangzui）演进与 4 周 MVP 落地路线图

> **文档状态**：已对齐最新 `crewai-base@35370ab` 多公司 Studio 底座（待执行 Phase 1R 底座重筑后开启 Phase 2 业务开发）  
> **当前基线**：分支 `feat/zhangzui-foundation`（初版 `dd6ece0` 基于老版 `crewai-base@8259ba8`；现已拍板切换至最新 **`crewai-base@35370ab`** 重筑底座；`main` 分支 `fea55b9` 保留原 `crew-stock` v0.5.0 参照）  
> **配套文档**：[`PRODUCT_POSITIONING.md`](./PRODUCT_POSITIONING.md) · [`PRD_MVP.md`](./PRD_MVP.md) · [`ARCHITECTURE.md`](./ARCHITECTURE.md) · [`张嘴（Zhangzui）-产品定位与架构全景.xmind`](../张嘴（Zhangzui）-产品定位与架构全景.xmind)

---

## 里程碑全景总览

```mermaid
flowchart LR
    P1R["Phase 1R（下一步优先）\n第 1 周：基于 crewai-base 35370ab 重筑底座\n28 原生表 + 0004 张嘴 5 项增强"]
    P2A["Phase 2A\n第 2 周：标的池 + X/TG/加密快引擎 + 推送闭环"]
    P2B["Phase 2B\n第 3 周：慢引擎注入 crew-stock 精华 & Studio 融合"]
    P2C["Phase 2C\n第 4 周：透明成绩单 + 4 大前台页 + TG 语音 ASR"]
    P3["Phase 3（第 2–3 个月）\n小圈子真实行情验证 & 付费频道试水"]
    P4["Phase 4（商业化演进）\n商用合规数据源 + 多公司 SaaS + Pro 模块"]

    P1R --> P2A --> P2B --> P2C --> P3 --> P4
```

---

## Phase 1R：基于最新 `crewai-base@35370ab` 重筑张嘴底座（🔜 立即前置）

**重筑背景**：`crewai-base@35370ab` 相比旧版 `8259ba8` 新增了 +23,004 行企业级能力（多公司 RBAC + 5 级数据范围 + 32 组复合外键 + AI Studio 可视化编排 + 模型中心/凭据预算池 + 原生 `vision`/`asr` 音视频引擎 + 结构化报告 PDF/H5 导出）。直接以 `35370ab` 为新骨架并嫁接我们已验证好的 5 项张嘴增强，可彻底免去后续重造多租户、预算池与语音引擎的大量返工。

| 交付项 | 目标规格与来源 | 验收门槛 |
|---|---|---|
| **主骨架迁入与包统一** | 以 `crewai-base@35370ab` 重筑 `src/zhangzui/` + `web/` + `alembic/0001–0003`（28 张原生规范表与 32 组复合外键），保留仓库内 `skills/`、`licenses/` 与全套产品文档/XMind | `alembic heads` 唯一且与 ORM 元数据 100% 一致；原生 Studio / Access / Media 测试通过 |
| **增量迁移 `0004` + 5 项张嘴增强** | ① `[program:collector]` + `CollectorRegistry` + `collector_jobs` 静默告警；<br>② `runs.queue`（`fast` ∥ `deep`）双通道隔离 Worker；<br>③ `ai/engine/crew.py` 替换为 `MySQLCrew`（落表 `crew_task_outputs`，零 SQLite）；<br>④ `files/service.py` 补齐 `.xlsx` 与 `pypdfium2` 扫描 PDF 渲染；<br>⑤ `invite_codes` 小圈子邀请码注册（绑定公司/部门/角色）+ `Dockerfile`(`longbridge` + `skills/`) + `compose.yaml`（`--profile rsshub`） | `ruff`、`pytest`（含双通道 + Collector + MySQLCrew + XLSX/PDF + 邀请码 + Studio/Access）、`pnpm test`、`pnpm build` 全部通过 |

> **Phase 1R 上线前实网核验项**：真实 MySQL 8 执行 `zhangzui db-upgrade`（`0001→0004`）、Docker 4 进程镜像构建冒烟、实网 LLM/ASR 探针联调。

---

## Phase 2：应用业务适配与 MVP 1.0 闭环（第 2–4 周）

按业务依赖拆分为 **6 个可独立验收的模块里程碑（B1–B6）**，严格不改动 `core/` 通用层，所有新表走增量 Alembic 迁移（`0005+`），前台 4 页通过 `modules/access/catalog.py` 的 `EXTENSIONS` 动态注册权限：

### 第 2 周（Phase 2A）：标的池 + 快引擎（X / TG / 加密）+ 对接 `jiami`
- **B1 · 统一多市场标的池（`modules/universe`）**
  - 建表 `entities`、`instruments`（支持美股 / 港股 / 加密 / 币股联动双映射及中英文别名归一化）；
  - 预置首批 **20–30 个核心标的**（AI/科技美股龙头 + 港股核心科技 + 加密主流）。
- **B2-Fast · 快信源采集与证据库（`modules/sources` + `CollectorRegistry`）**
  - 建表 `data_sources`、`evidence_items`（SHA-256 原始内容寻址 `blobs/` + 差异 `diff_json` + `fact`/`opinion`/`market_data` 分层 + **`visibility: public | private`** 隔离）；
  - 落地 **`rsshub_x`** 采集器：对接同机内网 `RSSHub + Redis`（X List 聚合防封）+ `tweet_id` 水位去重 + 静默空包告警 + `fxtwitter` 长文补抓 + 图片下载；
  - 落地 **Telegram 三层分层信源（文字 + 图片先行）**：
    - `telegram_public`：复用内网 RSSHub `/telegram/channel/<username>`（+ `t.me/s/` 兜底）采集公开快讯/大 V 频道，按 `(channel_id, message_id)` 水位去重 + 15–30s 连发合并 + L0 降噪；
    - `telegram_bot`：官方 Bot 接入管理员自建投研投递群，随手丢链接/截图/研报自动触发研判；
    - `jiami_private_inbound`：HMAC 签名私有入站接口，接收 `jiami` 推送的私人 TG 群精炼观点，强制 `visibility="private"` 仅管理员可见；
  - 落地 **`crypto_market`** 采集器：Bitget / Binance 公开 K 线、资金费率、OI、多空比 + 纯 Python 技术指标与异动触发。
- **B3-Fast & B4 · 快引擎工作流与统一「张嘴信号卡」（`modules/research` + `modules/signals`）**
  - 在 `bootstrap.py` 注册 `fast_kol_extract`（统一承接 X + Telegram 图文，复用 Studio 模型路由与 `vision`）与 `fast_crypto_scan`（跑在 `fast` 队列，5–10 秒出卡）；
  - 建表 `signals`（方向、3 句核心依据、参考区间、失效红线、反方风险、逐字原文、24h 多源共振分、`visibility` 隔离字段）。
- **B6-Core · 签名 Webhook 与首期推送（`modules/delivery`）**
  - 建表 `user_watchlists`、`delivery_channels`、`delivery_logs`；
  - 打通 **HMAC-SHA256 签名 Webhook** 直连 `jiami` 喂饭工作台 + Telegram 频道卡片推送，让首批信号在真行情中先跑起来。

### 第 3 周（Phase 2B）：慢引擎注入 `crew-stock` 精华 & Studio 融合
- **B2-Deep · 港美股基本面采集器（`longbridge_fundamentals` + `sec_edgar`）**
  - 从 `main` 分支精准移植长桥 CLI 18 项只读白名单采集、`Decimal` 跨次差异对比与财报/公告自动发现，并同步通过 `ai/engine/tools.py` `register_skill` 暴露为可信只读工具；
  - 接入免费 **SEC EDGAR**（10-K / 10-Q / 8-K）补齐美股英文原始披露；
  - 联动 `modules/files` 的 `.xlsx` 与 `pypdfium2` 扫描 PDF 页渲染能力，支持用户上传研报/电话会纪要直接入证据池。
- **B3-Deep · 港美股深度研究、防幻觉估值与报告导出（`deep_equity_research`）**
  - 建表 `entity_profiles`（标的当前最新基本面摘要、估值区间、核心逻辑与历史版本）；
  - 移植并重构 `check_evidence` 逐字原句校验、`source_field_issues` 口径防幻觉拦截、以及 `EPS × PE` 情景估值与盈亏比 ≥ 2 硬门槛（同时注册为可信校验工具）；
  - 注册进 `bootstrap.py` 跑在 `deep` 队列（加载 `skills/` 长桥 4 官方技能 + `MySQLCrew` 零 SQLite），自动更新标的档案、产出「财报红绿灯 / 估值区间 / 逻辑证伪」信号卡，并可对接 Studio 报告中心导出 PDF/H5 研报。

### 第 4 周（Phase 2C）：透明成绩单 + 4 大前台页 + Telegram 语音 ASR 闭环
- **B5 · 事前冻结与自动成绩单（`modules/scorecard`）**
  - 建表 `signal_snapshots`（发布瞬间不可变冻结价与条件）与 `signal_outcomes`（自动结算表）；
  - 在 `collector` 注册成绩单定时结算插件：自动按真实行情结算加密 `1h/4h/24h` 与港美股 `1d/5d/20d` 的涨跌幅、胜率、MFE/MAE，错单永不删除。
- **B6-UI & ASR · 4 大极简前台页（动态菜单分权）+ 接通原生语音转写**
  - 通过 `access/catalog.py` `EXTENSIONS` 注册前台 4 页：**张嘴信号流（首页）**、**标的研判页**、**透明成绩单**、**信源与推送**；为小圈子预设 `viewer` / `member` 角色（登录后只看极简 4 页，完全隐藏 9 组复杂 Studio 后台菜单），`admin` 享有完整前台 + Studio 后台与私有源叠加开关；
  - 直接打通 Telegram 语音附件（`.ogg`/`.mp3`/`.m4a`）到 `crewai-base@35370ab` 原生 `ai/engine/media.py` **`asr`** 引擎的自动转写存证与信号抽取闭环；
  - 实机部署到 `/zhangzui/` + 内网 `rsshub`，签发首批邀请码给 10–30 人种子小圈子试跑 1 个月。

> **范围守门提示**：本阶段明确**不纳入期货市场**，全部精力聚焦港美股 + 加密货币 + 币股联动与 X/Telegram 分层信源闭环。

---

## Phase 3：真实行情验证与零重开发试水收费（第 2–3 个月）

- **产品打磨**：基于 1–2 个月真实成绩单与小圈子高频反馈，直接在 Studio 后台无发版调优提示词、共振权重与 10 秒卡片信息密度，淘汰高噪声信源。
- **商业化最小验证（不急着写重型支付）**：
  - 将「张嘴」产出的结构化信号卡与 PDF/H5 财报快评，通过 **私密 Telegram 付费频道 / Discord 付费角色 / Whop** 面向 30–100 名早期付费用户试水；
  - 用真实续费数据验证核心付费驱动点（美股财报快评 vs X/TG 大 V 共振 vs 加密异动）及合理定价。

---

## Phase 4：多公司 SaaS 与进阶 Pro/VIP 模块（商业化放量期）

当 Phase 3 沉淀出 **3–6 个月不可篡改公开成绩单** 与明确续费模型后启动（因底座已原生具备多公司 RBAC 与凭据预算池，此阶段几乎无重构成本）：

1. **商用合规数据源无缝切换**：通过既有的 Source Adapter 抽象，将 RSSHub 小号与个人长桥授权替换为合规商用数据源（合规 X API + 商用美股财报/延迟行情 API 如 FMP / Polygon / EODHD），核心研判与信号层零重写；
2. **商业计费与多公司租户放量**：基于已有的多公司 `companies`、角色动作码与 `credentials` 预算预占机制，补接海外收款（Stripe / Lemon Squeezy / Paddle）与权益分层（Free / Pro / VIP / 团队版），实行「公共标的池全站共享 + 自定义深研/Studio 编排按配额计费」；
3. **回归进阶重度模块（作为 Pro/VIP 差异化权益）**：按需从 `main` 分支重新引入并现代化升级 6 因子供应链传导图、商业合同履约台账、行业横向对比批处理；探索 TradingView 点位联动与更多公开市场指标。
