# 张嘴（Zhangzui）架构蓝图：基于 `crewai-base@35370ab` 的三合一融合设计

> **文档状态**：已对齐最新 `crewai-base@35370ab` 主骨架（待执行 Phase 1R 底座重筑后进入 Phase 2 业务适配）  
> **配套文档**：
> - 产品定位与红线：[`docs/PRODUCT_POSITIONING.md`](./PRODUCT_POSITIONING.md)
> - MVP 1.0 需求规格：[`docs/PRD_MVP.md`](./PRD_MVP.md)
> - 4 周演进路线图：[`docs/ROADMAP.md`](./ROADMAP.md)
> - 思维导图全景：[`张嘴（Zhangzui）-产品定位与架构全景.xmind`](../张嘴（Zhangzui）-产品定位与架构全景.xmind)

---

## 1. 整体系统架构图

```mermaid
flowchart TB
    subgraph Sources["数据采集层（可插拔 Source Adapter · 支持 public / private 可见性隔离）"]
        S1["X 大 V 适配器\n内网 RSSHub (X List)\n+ fxtwitter 长文补抓\n（商业化无缝换商用 X API）"]
        S4["Telegram 三层信源\nL1 公开频道 (RSSHub / t.me/s)\nL2 自建投递 Bot (图文/语音)\nL3 jiami 私有入站 (仅 admin 可见)"]
        S2["港美股基本面适配器\n长桥 CLI 18 项只读\n+ SEC EDGAR 10-K/10-Q/8-K\n（商业化无缝换 FMP/Polygon）"]
        S3["加密市场适配器\nBitget / Binance 公开行情\nK 线 / 费率 / OI / 多空比"]
    end

    C["Collector 常驻进程 + 私有入站网关\nSHA-256 blobs 去重 / L0 降噪 / 水位与短窗合并 / 静默断流告警"]

    S1 --> C
    S4 --> C
    S2 --> C
    S3 --> C

    subgraph Engine["执行与 AI Studio 底座（crewai-base@35370ab + 双通道 + MySQLCrew）"]
        MC["企业级模型中心 & 多模态引擎\n多协议 / 凭据池与日预算预占 / 路由回退\n原生 Vision 看图 + 原生 ASR 语音转写 (.ogg/.mp3)"]
        W1["fast 队列 · 快引擎（5–10s）\n直调网关 + Studio 图流快节点\n输出: X 与 TG 观点 / 加密异动 / 共振"]
        W2["deep 队列 · 慢引擎（2–5m）\nspawn 子进程 + CrewAI 1.15.30 (MySQLCrew 零 SQLite)\n长桥 4 Skills + register_skill 防幻觉 + EPS×PE\n支持 Studio 报告中心导出 PDF / H5"]
        MC --> W1
        MC --> W2
    end

    C -- "高实时事件（X / TG / 加密异动）" --> W1
    C -- "财报 / 公告 / 定时深研 / 上传研报" --> W2

    SIG["统一「张嘴信号卡」中心（modules/signals）\n10 秒可读首屏 4 要素 · 逐字原文下钻 · 24h 多源共振 · public/private 强隔离"]

    W1 --> SIG
    W2 --> SIG

    SC["透明成绩单（modules/scorecard）\n发布瞬间冻结事前快照（不可删改）\n加密 1h/4h/24h · 港美股 1d/5d/20d\n自动结算胜率 / 平均收益 / MFE / MAE"]
    DL["对外喂饭推送与动态权限前台（modules/delivery + access）\nHMAC 签名 Webhook → jiami 实盘工作台\nTG 频道 / Discord 卡片\n动态菜单分权: 普通用户极简 4 页 · 管理员独享 Studio 后台"]

    SIG --> SC
    SIG --> DL
```

---

## 2. Phase 1R（底座重筑目标）—— `crewai-base@35370ab` 主骨架 + 5 项张嘴增强

### 2.1 直接继承自最新 `crewai-base@35370ab` 的 28 张原生规范表（Alembic `0001`–`0003`）
- **组织、身份与权限（11 张，`modules/access` + `modules/auth`，含 32 组同公司复合外键）**：
  `companies`、`departments`、`admin_users`、`admin_sessions`、`roles`、`permission_menus`、`permission_actions`、`user_roles`、`role_actions`、`role_departments`、`audits`
- **配置、AI Studio、模型中心与凭据预算池（10 张，`modules/studio` + `modules/models` + `modules/system`）**：
  `system_config`、`definitions`、`definition_versions`、`runtime_settings`、`model_profiles`、`model_bindings`、`model_secrets`、`credentials`、`credential_reservations`、`model_catalog`
- **文件、会话、运行与用量（7 张，`modules/files` + `modules/runs` + `modules/usage`）**：
  `files`（含文档、图片、音频 `.ogg/.mp3/.wav/.m4a/.flac`、视频 `.mp4/.webm`）、`conversations`、`messages`、`runs`、`run_events`、`model_usage`、`worker_state`

### 2.2 为「张嘴」叠加的 5 项底座增量（Alembic `0004_zhangzui_extensions.py`，共 31 张底座表）
| 增量编号 | 涉及模块 / 表 | 职责与补齐能力 |
|---|---|---|
| **E1 · 独立 Collector 引擎** | `ai/collector.py`、`modules/collector/`、新增 `collector_jobs`、扩展 `worker_state` | 新增 `supervisord.conf` 第 4 常驻进程 `[program:collector]`，支持插件式 `CollectorRegistry`、指数退避、静默断流 `alert_active` 告警、手动触发与三通道独立心跳 |
| **E2 · Fast / Deep 双通道隔离** | `ai/worker.py`、扩展 `runs.queue` 与队列索引 | `fast` 低延迟通道（直调/轻图流，5–10 秒）∥ `deep` 独立 `spawn` 子进程通道（CrewAI `1.15.30` 深研，2–5 分钟），物理分道互不阻塞 |
| **E3 · `MySQLCrew` 零 SQLite** | `ai/crew_storage.py`、`ai/engine/crew.py`、新增 `crew_task_outputs` | 将 `ai/engine/crew.py` 中的默认 `Crew(...)` 替换为 `MySQLCrew`，彻底杜绝容器运行期 SQLite 落盘 |
| **E4 · 财报表格与扫描 PDF 渲染** | `modules/files/service.py` | 在保留原生音视频解析的基础上，补齐 `.xlsx`（`openpyxl`）解析与 `pypdfium2` 扫描 PDF 页渲染转图 + SHA-256 指纹 |
| **E5 · 邀请码注册与投研容器栈** | `modules/auth/`、新增 `invite_codes`、`Dockerfile`、`compose.yaml` | 轻量邀请码自助注册（自动绑定指定公司、部门与预设角色）；Docker 内预装校验版 `longbridge` CLI + `skills/` + 可选 `--profile rsshub` 内网 `rsshub + redis` |

---

## 3. Phase 2（下一步业务适配接入点，Alembic `0005+`）

严格遵循目录边界（不向 `core/`、`db/` 耦合具体金融业务），在 `src/zhangzui/modules/` 中插拔 **6 个业务域**，并在 `src/zhangzui/bootstrap.py` 显式注册工作流、采集插件与 Studio 可信工具（`register_skill`），同时在 `modules/access/catalog.py` 的 `EXTENSIONS` 中注册前台 4 页权限：

| 业务模块 | 规划数据表（增量迁移 `0005+`） | 核心职责与权限/隔离设计 |
|---|---|---|
| **`modules/universe`** | `entities`、`instruments` | 统一多市场标的池（美股 `NVDA.US` / 港股 `700.HK` / 加密 `BTCUSDT` / 同主体币股双映射与别名归一化）；同公司公共共享 |
| **`modules/sources`** | `data_sources`、`evidence_items` | 管理可插拔采集插件（`rsshub_x` / `telegram_public` / `telegram_bot` / `jiami_private_inbound` / `longbridge_fundamentals` / `sec_edgar` / `crypto_market`）与不可变 SHA-256 证据库（`fact`/`opinion`/`market_data` + `diff_json` + **`visibility: public \| private`**）；私有入站仅 `admin` 可见 |
| **`modules/research`** | `entity_profiles` | 注册 `fast_kol_extract`（统一覆盖 X + Telegram 图文及原生 `media.py` `asr` 语音转写）、`fast_crypto_scan`、`deep_equity_research`；将长桥 18 项采集、`check_evidence`、`source_field_issues`、`EPS×PE` 同步注册为 Studio `register_skill` 可信工具，并支持通过 Studio 报告中心导出 PDF/H5 |
| **`modules/signals`** | `signals` | 统一「张嘴信号卡」（方向、3 句依据、参考区间、失效红线、反方风险、逐字原文引用、24h 多源共振分、管理员事后批注、**`visibility` 强隔离**）；所有公开查询与对外推送强约束 `visibility='public'` |
| **`modules/scorecard`** | `signal_snapshots`、`signal_outcomes` | 发布瞬间不可变事前快照 + `collector` 自动按真实行情结算 `1h/4h/24h`（加密）与 `1d/5d/20d`（港美股）胜率、平均收益、MFE/MAE；错单永不删除 |
| **`modules/delivery`** | `user_watchlists`、`delivery_channels`、`delivery_logs` | 个人自选池、HMAC 签名 Webhook（对接 `jiami` 喂饭工作台）与 TG 频道 / Discord 推送（含重试与审计日志）；按 `user_id`（及多公司 `company_id`）隔离 |

### 前台极简 4 页与后台 Studio 动态分权机制
利用 `modules/access` 的服务端动态菜单与动作码：
- **小圈子 `viewer` / `member` 角色**：仅授予 `EXTENSIONS` 中注册的 4 个前台页面（`/signals`、`/universe`、`/scorecard`、`/delivery`）及对应读写动作，登录后界面极度干净，**完全隐藏 9 组复杂后台菜单**；
- **`admin` 角色**：独享全部前台 + 完整 **AI Studio 可视化编排、模型中心/预算/路由、Vision/ASR 探测、组织权限与操作审计** 后台。

---

## 4. 关键架构红线（所有阶段必须坚守）

1. **零实盘密钥、零自动下单**：本仓库绝不引入券商/交易所下单接口或托管用户交易私钥；实盘执行由独立系统（如 `jiami`）订阅 Webhook 完成。
2. **MySQL 8 唯一事实源**：所有新增业务表必须走 SQLAlchemy 2 + Alembic 迁移（遵循 `0003` 同公司复合约束约定），严禁重新引入旧版单表 JSON 或 SQLite 运行时回退。
3. **事实与推测强隔离**：程序层负责去重、哈希、差异、`Decimal` 运算、逐字原文校验与字段口径校验；LLM 输出必须经 Pydantic 强校验，严禁将未核实资料升级为已核实事实。
4. **公私可见性双重隔离 + Adapter 解耦**：公共标的与信号池按公司共享（一份 AI 算力服务所有人），个人自选与推送挂 `user_id`；`jiami` 推送的私人 TG 群观点强制标记 `visibility='private'` 仅管理员可见，绝不进公共信号流、公开成绩单或对外频道推送；所有外部信源通过标准采集插件接入，保证未来无缝切换商用合规 API。
5. **聚焦港美股与加密货币**：明确暂不纳入期货市场，不在主线引入主力合约换月与高杠杆期货咨询复杂度。
