# 张嘴（Zhangzui）产品需求文档 · MVP 1.0（Phase 2 业务规格）

> **文档状态**：已确认需求规格（对应 Phase 2 业务适配阶段）  
> **上游依据**：[`docs/PRODUCT_POSITIONING.md`](./PRODUCT_POSITIONING.md)  
> **配套路线**：[`docs/ROADMAP.md`](./ROADMAP.md) · [`docs/ARCHITECTURE.md`](./ARCHITECTURE.md) · [`张嘴（Zhangzui）-产品定位与架构全景.xmind`](../张嘴（Zhangzui）-产品定位与架构全景.xmind)

---

## 1. MVP 1.0 产品目标与范围收口

在 Phase 1 底座（CrewAI `1.15.30`、双通道 Worker、独立 Collector、4 槽位加密多模态模型中心、多角色邀请认证、Vue 3 前端、4 进程单容器部署）之上，用极度克制的范围跑通 **「每日必看 + 可接 `jiami` 实盘验证」** 的完整投研信号闭环：

1. **首批标的池收口到 20–30 个高关注核心标的**：
   - **美股 AI / 科技龙头 & 币股联动**：`NVDA.US`、`TSLA.US`、`AAPL.US`、`MSFT.US`、`GOOGL.US`、`META.US`、`AMZN.US`、`PLTR.US`、`MU.US`、`AMD.US`、`AVGO.US`、`MSTR.US`、`COIN.US`、`HOOD.US` 等；
   - **港股核心科技**：`700.HK`（腾讯）、`9988.HK`（阿里）、`3690.HK`（美团）、`1810.HK`（小米）等；
   - **加密货币主流**：`BTCUSDT`、`ETHUSDT`、`SOLUSDT` 等；
   - **币股双映射**：同一公司主体（如 NVIDIA）同时绑定美股正股 `NVDA.US` 与 Bitget 币股永续合约 `NVDAUSDT`，实现美股盘中/盘外跨市场联动研判。
2. **三条核心信号管线**：X 大 V 实时观点管线 + 港美股基本面/财报深研管线 + 加密衍生品/技术异动管线。
3. **四大前台极简核心页面**（同时适配移动端 H5）+ **一个标准签名 Webhook 输出口**（对接 `jiami` 喂饭工作台）+ **TG/Discord 卡片推送**。

---

## 2. 对旧仓库的精准取舍决议（留 / 改 / 砍 / 暂缓）

### 2.1 `crewai-base` 底座（已在 Phase 1 完成复用与 5 项定向升级）
| 底座原限制 | 张嘴 Phase 1 升级结果 |
|---|---|
| 无定时采集进程 | 新增常驻 `[program:collector]` 与插件式 `CollectorRegistry`（含指数退避与静默断流告警） |
| 单队列串行 Worker | 升级为 `fast`（直调低延迟）∥ `deep`（`spawn` 子进程隔离 CrewAI `1.15.30`）双队列物理分道 |
| 工作流仅吃纯文本与单 LLM | 扩展为 `WorkflowContext`，支持多槽位 `llm_for(purpose)` / `complete_for(purpose)` 与多模态 payload |
| 网关纯文本且写死 4096 tokens | 支持 `image_url` 多模态、可配 `default_max_tokens`、关闭思考模式（DeepSeek 兼容）、容错 JSON 抽取 |
| 仅单管理员账号 | 升级为 `admin` / `member` / `viewer` 多角色 + 邀请码 + 预留 `plan_tier` / `plan_expires_at` |

### 2.2 `crew-stock` 业务遗产（Phase 2 精准抽取，绝不整库搬运）
| 原 `crew-stock` 模块 | 处置决议 | 在「张嘴」中的产品定位 |
|---|---|---|
| `longbridge.py`（18 项白名单采集 + SHA-256 去重 + `Decimal` 差异） | ✅ **抽取重构** | 港美股慢引擎的事实采集适配器，入库改走 SQLAlchemy 规范表 |
| `discovery.py`（财报/公告自动发现 + `source_field_issues` 防幻觉） | ✅ **完整保留** | **核心壁垒**：自动拦截编造日期、币种、GAAP 口径、数量级错误 |
| `workspace.py`（`check_evidence` 逐字原句校验 + 事实/观点分层） | ✅ **留校验、去阻塞** | 保留自动逐字核验与证据溯源；去掉“全记录须人工确认才能生效”的阻塞门，改为自动出卡 + 管理员事后批注/纠错 |
| `decisions.py`（`PlanProposal`、`EPS×PE` 情景、盈亏比 ≥ 2 硬门槛） | ✅ **只留估值校验** | 用于生成港美股信号卡的参考区间与失效红线；**砍掉本地模拟撮合器**（由统一成绩单替代） |
| `research.py`（CrewAI Flow + 长桥 4 官方 Skills） | ✅ **改造为标准 Workflow** | 注册进 `bootstrap.py` 运行在 `deep` 队列，专做财报/公司深度研究 |
| `assets.py`（PDF 页渲染多模态解析） | ✅ **已融入 `modules/files`** | 支撑扫描版 PDF 研报、财报图表与 K 线截图的视觉识别 |
| `store.py`（单表 JSON 锁库）、原生 JS 前端、旧认证 | ❌ **全部丢弃（已清除）** | 全面由 Phase 1 全新 14 张关系表、Alembic 与 Vue 3 前端替代 |
| 6 因子供应链图、商业合同履约台账、整行业批处理 | ⏸️ **MVP 暂缓** | 避免首版过重；待核心信号跑出正反馈后作为 Pro/VIP 进阶模块回归 |

---

## 3. 核心业务域与功能规格（6 大模块）

### 3.1 统一标的与资产池（`modules/universe`）
- **主体与代码分离**：
  - `entities`：公司或加密项目主体（如 NVIDIA、Tencent、Bitcoin），维护所属板块、核心标签、跟踪状态。
  - `instruments`：具体交易代码与市场（`us_stock` / `hk_stock` / `crypto_perp` / `crypto_spot` / `stock_token`），支持同一主体绑定多个交易标的（例如 `NVDA.US` ↔ Bitget `NVDAUSDT`），并维护常见中英文别名映射（防止 LLM 瞎猜代码）。

### 3.2 可插拔采集源与不可变证据库（`modules/sources`）
所有采集源均通过 Phase 1 的 `CollectorRegistry` 接入，原始载荷按 SHA-256 落盘 `blobs/` 去重并生成差异 `diff_json`，每条证据强制打标 `fact`（财报/SEC/官方公告）、`opinion`（大 V/媒体/研报观点）或 `market_data`（实时/周期行情与衍生品数据）：

1. **X 大 V 适配器（`rsshub_x`）**：
   - 对接同机内网 `RSSHub + Redis`（通过 `docker compose --profile rsshub` 启动，不暴露公网端口）；
   - 采用 **X List 聚合轮询**（`/twitter/list/<list_id>?format=json`，3–5 分钟间隔 + 多小号 `TWITTER_AUTH_TOKEN` 轮换）大幅降低请求频次与 429 限流风险；
   - **三道保障**：① `tweet_id` 水位去重（首次绑定只记最新水位，不把旧推文当新信号发）；② **静默断流守卫**（检测空包/残缺响应，自动拉响 `alert_active` 标红告警）；③ **L0 降噪 + L0.5 长文补抓**（滤纯转推/广告，遇 X Articles 截断自动调用 `api.fxtwitter.com` 补拉全文，并下载配图交 `vision_parse` 读图）。
2. **港美股基本面适配器（`longbridge_fundamentals` + `sec_edgar`）**：
   - 移植长桥 CLI 18 项白名单只读采集（公司概况、行情、三表、业务分部、一致预期、估值、新闻、80 条公告、电话会搜索等）+ 跨次 `Decimal` 差异对比；
   - 补充免费 **SEC EDGAR**（10-K / 10-Q / 8-K 官方原文）弥补长桥英文财报与披露缺口；
   - 支持用户手动上传电话会逐字稿、PDF 研报或截图直接触发深研。
3. **加密市场适配器（`crypto_market`）**：
   - 直连 Bitget / Binance 公开 API 拉取 K 线、资金费率、持仓量（OI）、多空比；
   - 纯 Python 确定性计算基础技术指标（EMA20/EMA50、RSI14、ATR14、布林位置与异动阈值），仅在触发显著结构或衍生品异动时送入快引擎，避免空烧 Token。

### 3.3 双速研究工作流与标的档案（`modules/research`）
在 `bootstrap.py` 显式注册 3 个版本化核心工作流，绑定 Phase 1 已建好的 4 个模型槽位（`fast_signal` / `vision_parse` / `deep_research` / `valuation_plan`）：

| 工作流 ID | 队列 | 使用槽位 | 输入与核心处理 | 产出物 |
|---|---|---|---|---|
| `fast_kol_extract` | `fast`（5–10s） | `fast_signal` + 可选 `vision_parse` | X 推文 / 长文 / K 线配图 → 抽取标的、立场、关键论据、提及点位、失效条件与原文引用 | 观点型 / 机会型信号卡 |
| `fast_crypto_scan` | `fast`（5–10s） | `fast_signal` | 加密 K 线指标 + 资金费率/OI/多空比异动快照 → 结合确定性数值生成短线结构化研判 | 异动型 / 波段机会信号卡 |
| `deep_equity_research` | `deep`（2–5m） | `deep_research` + `valuation_plan` | CrewAI `1.15.30` Flow + 长桥 4 官方 Skills + 历史档案 + `check_evidence` 逐字核验 + `source_field_issues` 防幻觉 + `EPS×PE` 情景与盈亏比 ≥ 2 校验 | 更新 `entity_profiles` 标的档案 + 财报红绿灯 / 估值区间 / 逻辑证伪信号卡 |

### 3.4 统一「张嘴信号卡」（`modules/signals`）
快慢引擎的产出全部归一化为统一的 **SignalCard**，确保用户 **10 秒内看懂、想核查能一秒下钻**：

- **首屏强制只露 4 项（极简降噪）**：
  1. **方向与状态标签**：看多观察 / 看空警示 / 财报红绿灯（Beat/Inline/Miss）/ 逻辑证伪 / 异动提醒 + 市场标签（美股 / 港股 / 加密 / 币股共振）；
  2. **3 句话核心触发依据**：高度凝练的结构化要点，明确标出 `[事实]` 或 `[观点]`；
  3. **参考区间与失效红线**：参考关注区间、目标/基准估值位、**必须显式写出的逻辑失效条件**；
  4. **置信度与信源历史战绩**：多源共振分 + 该信源近 30 天真实胜率徽章（来自 Scorecard）。
- **侧滑抽屉「查依据」（硬核下钻）**：
  - 逐字原文摘录（带来源链接、采集时间与证据 ID）；
  - 财报/指标变化差异预览与 `bear / base / bull` 估值假设（港美股）；
  - 反方证据与主要风险点、防幻觉校验拦截记录（`gaps`）；
  - 管理员事后批注与纠错记录（不覆写原始快照，仅追加批注）。
- **多源 24 小时共振合并**：
  - 同一标的在 24 小时内同时出现来自不同类型信源（如 X 大 V 观点 + 财报/公告变化 + 币股/加密异动）的同向或反向信号时，自动计算**多源共振分**与多空分歧提示，并在信号流支持「仅看多源共振」筛选。

### 3.5 事前冻结与透明成绩单（`modules/scorecard`）
- **发布瞬间事前冻结（`signal_snapshots`）**：
  - 每张可量化追踪的信号卡发出时，系统立即拉取并冻结当前基准价、方向、参考区间、失效价位、核心摘要与证据哈希；
  - 冻结记录为 **不可变（append-only）**，任何人都不能事后篡改价格或删除错单。
- **自动多窗口结算（`signal_outcomes`）**：
  - 由 `collector` 定时拉取公开行情自动结算：
    - 加密标的：`1h` / `4h` / `24h`（可选 `72h`）；
    - 港美股标的：`1d` / `5d` / `20d`（按交易日历对齐）；
  - 计算并持久化：区间涨跌幅、是否命中方向、最大有利偏移（**MFE** / 最大浮盈）、最大不利偏移（**MAE** / 最大浮亏）、是否触发失效位；
  - 支持按 **信源（如黄总 / 财报引擎 / 加密异动）**、**市场**、**信号类型**、**时间段** 维度公开排行与复盘。

### 3.6 对外投递与小圈子权限（`modules/delivery`）
- **签名 Webhook（首期重点对接 `jiami` 喂饭工作台）**：
  - 推送标准 JSON 信号载荷（含 `signal_id`、`entity`、`instruments` 多市场代码、方向、周期、参考区间、失效条件、置信度、证据摘要、时间戳），采用 HMAC-SHA256 签名防伪造；
  - 内置失败指数退避重试与投递审计日志，绝不阻塞主信号生成。
- **社群 / 个人推送频道**：
  - 支持 Telegram Bot 频道卡片推送、Discord Webhook 卡片推送（带一键回链 Web 查依据）；
  - 推送规则支持按市场、自选池（`user_watchlists`，按 `user_id` 隔离）、最低置信度与是否仅推共振信号过滤。
- **小圈子多角色权限边界（延续 Phase 1 `users` 模型）**：
  - `admin`：全权限（模型配置、采集源与 RSSHub Token 告警维护、邀请码签发/撤销、用户管理、信号事后批注、全站 Webhook 管理）；
  - `member`：查看全站信号/档案/成绩单、维护个人自选与个人通知频道、手动发起限额内深研/快筛运行、上传研报文件；
  - `viewer`（默认邀请制小圈子角色）：只读浏览信号流、标的研判、成绩单与配置个人自选筛选（不消耗额外深度模型配额）。

---

## 4. 前台信息架构与页面规划（Vue 3 + Element Plus + H5 适配）

底座原有的「工作台健康 / 运行队列 SSE / 采集调度 / 文件资料 / 模型 4 槽位 / 用量看板 / 成员邀请与系统设置」收拢为**后台管理区（`admin` / 运维视角）**；前台主打 **4 个极简高频核心页面**，并做好移动端 H5 响应式体验：

1. **张嘴信号流（前台首页 `/signals`）**
   - 顶部一键筛选：`全部 / 美股 / 港股 / 加密 / 仅看多源共振 / 我的自选`；
   - 卡片流严格控制首屏 4 要素，一屏手机可读 2–3 张卡；
   - 点击「查依据」唤出侧滑抽屉，完整展示逐字原文、财报差异与反方风险。
2. **标的研判页（`/universe/:entityId`）**
   - 左侧核心标的池（20–30 个标的，支持按市场/涨跌/最新信号热度排序）；
   - 右侧一屏看全：**基本面红绿灯 + 估值区间（慢引擎）** + **近 7 天 X 大 V / 异动观点流（快引擎）** + **历史逻辑变更轨迹** + **一键触发深度重研**（`admin`/`member`）。
3. **透明成绩单（`/scorecard`）**
   - 顶部核心 KPI（总追踪信号数、整体胜率、平均收益、平均 MFE/MAE）；
   - 按「信源排行榜」「市场对比」「时间段」切片展示，点击任意信源可下钻查看其全部历史信号明细（含错单，透明不遮掩）。
4. **信源与推送（`/delivery` & `/sources`）**
   - **信源健康面板**（管理员）：X List / RSSHub 状态指示灯（token 失效或空包立刻标红告警）、长桥 CLI 授权探针、SEC/加密采集频率与一键触发；
   - **推送与自选管理**：一键配置对接 `jiami` 的签名 Webhook（含测试发送与投递日志）、小圈子 TG 频道 / Discord 机器人配置与个人自选清单。

---

## 5. MVP 1.0 验收标准（Definition of Done）

1. **快引擎端到端闭环**：内网 RSSHub 拉取 X List 新推文（含长文/配图）或加密衍生品异动触发后，10 秒内生成合法「张嘴信号卡」，落库 MySQL 并成功送达 TG 频道与 `jiami` Webhook；
2. **慢引擎端到端闭环**：对核心美股/港股（如 `NVDA.US`、`700.HK`）执行深度研究，完整走通长桥 18 项采集 + SEC 披露 + CrewAI `1.15.30`（零 SQLite 写入）+ `check_evidence` / `source_field_issues` 防幻觉拦截 + `EPS×PE` 确定性校验，自动更新标的档案并产出信号卡；
3. **成绩单真实结算**：每条发布信号均自动生成不可变事前快照，并由 `collector` 按真实行情完成至少 1 个完整窗口的胜率、收益、MFE/MAE 结算；
4. **质量门禁**：全量通过 `uv run ruff check .`、`uv run pytest`、`pnpm --dir web test`、`pnpm --dir web build` 及独立 Alembic 迁移核查。
