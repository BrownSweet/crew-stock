# 张嘴（Zhangzui）项目上下文

> 本文件是开发者与多 AI Agent 协作时的核心上下文基线。完整产品定位、需求规格与演进节奏请查阅：
> - 思维导图全景：[`张嘴（Zhangzui）-产品定位与架构全景.xmind`](张嘴（Zhangzui）-产品定位与架构全景.xmind)
> - 产品定位总纲：[`docs/PRODUCT_POSITIONING.md`](docs/PRODUCT_POSITIONING.md)
> - MVP 需求规格：[`docs/PRD_MVP.md`](docs/PRD_MVP.md)
> - 演进路线图：[`docs/ROADMAP.md`](docs/ROADMAP.md)
> - 技术架构蓝图：[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)

## 产品定位与生态边界

- **张嘴（本项目，`/zhangzui/`）**：面向**港美股与加密货币**的 **AI 投研证据聚合与结构化信号生成平台**（后台极硬：防幻觉证据链 + 确定性估值校验；前台极傻瓜：10 秒可读信号卡 + 不可篡改事前冻结成绩单；**明确暂不纳入期货市场**）。
  - 原生消费**公开 / 合规 / 自建信源**（X 精选大 V List、**Telegram 公开频道 `telegram_public`、自建投递 Bot `telegram_bot`**、长桥只读基本面、SEC EDGAR、交易所公开行情、用户上传研报），**绝不在张嘴重复托管私人 Telethon 账号**；
  - 私人 TG 付费群观点仅允许由 `jiami` 通过 HMAC 签名私有入站 Webhook 推入 **`visibility="private"`** 隔离层（**仅 `admin` 可见**，绝不进入小圈子/商业化公共池或对外分发）；
  - 语音消息处理直接复用最新 `crewai-base@35370ab` `ai/engine/media.py` 原生内置的 **`asr` 语音转写引擎**（支持 `.ogg/.mp3/.wav/.m4a/.flac` 及多协议凭据预算池，Phase 2A 先通图文、Phase 2C 接通 TG 语音自动转写）；
  - **坚决不碰用户私钥、不存实盘交易密钥、不替用户自动实盘下单**；
  - 产品定性为「AI 投研证据聚合与量化条件/事件提醒软件」，必须明确区分事实/观点/情绪并附原文引用与失效红线，严禁“稳赚/带单/保底”等违规荐股表述。
- **喂饭（`jiami`，`/jiami/`）**：独立私人交易执行与免翻墙 Telegram 看群工作台，唯一托管私人 Telethon 账号与个人实盘密钥，通过订阅张嘴输出的 HMAC 签名 Webhook 信号执行风控与实盘跟单（张嘴的 0 号实盘检验消费端 & 私有 TG 信源隔离墙）。
- **`crewai-base`（`35370ab`） / 旧 `crew-stock`（`main` 分支）**：最新 `crewai-base@35370ab`（多公司 RBAC + AI Studio + 模型中心与凭据预算池 + 原生 `vision`/`asr` 多模态 + 报告导出）作为张嘴 Phase 1R 重筑主骨架（保持原仓库纯净不动）；旧 `crew-stock` v0.5.0 完整保留在 `main` 分支（`fea55b9`）作为历史档案与防幻觉/长桥采集/估值精华抽取参照，当前分支 `feat/zhangzui-foundation` 不兼容旧 JSON 单表、旧 SQLite 或旧原生 JS 前端。

## 商业化演进与三大架构基石

采用 **「轻启动、留后门」** 战略：首期走「自用 + 邀请制小圈子」（第 1 月跑通闭环与成绩单 → 第 2–3 月以付费频道/社群低成本验证续费意愿 → 沉淀 3–6 个月成绩单后出海升级多用户 SaaS）。借助最新 `crewai-base@35370ab` 底座，所有开发必须坚守三大基石：

1. **Source Adapter 采集抽象**：RSSHub（小号池）与个人长桥 CLI 仅限自用与受控小圈子内测；所有信源封装为标准 `CollectorSpec` 插件，未来商业化可无缝替换为合规商用 API，下游零重写。
2. **多公司动态分权与公私双隔离**：依托 `modules/access` 的动态菜单与 `EXTENSIONS`，小圈子普通用户（`viewer`/`member`）只见极简前台 4 页，管理员独享完整 Studio 后台；公共标的/信号池按公司共享（一份 AI 算力服务所有人），个人自选与推送挂 `user_id`，`jiami` 私有入站强制 `visibility="private"` 仅管理员可见。
3. **证据与合规一等公民**：所有关键结论保留 SHA-256 证据引用、逐字摘录校验、字段口径防幻觉检查与逻辑失效条件，事前成绩单快照不可篡改、错单永不删除。

## 技术栈与运行链路

- 底座骨架：最新 `crewai-base@35370ab`（28 张原生规范表 + Alembic `0001`–`0003` + 32 组同公司复合外键）+ 张嘴 `0004` 五项增量增强（Collector / Fast-Deep 双通道 / `MySQLCrew` / XLSX+扫描 PDF / 邀请码）。
- 后端：Python 3.12 + FastAPI + SQLAlchemy 2 + Alembic + MySQL 8 + CrewAI `1.15.30`（`MySQLCrew` 零 SQLite 落盘）+ ReportLab。
- 前端：Vue 3 + TypeScript + Vite 7 + Element Plus + Vitest（动态菜单分权，前台 4 页适配移动端 H5）。
- 运行架构：

```text
浏览器 ──▶ Nginx (8080) ──▶ API (FastAPI + SSE) ──▶ MySQL 8 (唯一状态事实源)
                                                        ▲        ▲
                                                        │        │
                   Worker (fast 线程 ∥ deep spawn 子进程)┘        └ Collector (定时采集与巡检)
```

## 目录边界

- `core/`、`db/`：通用技术基础，禁止写入具体金融业务逻辑。
- `ai/`：AI Studio 图工作流引擎（`engine/`，含多协议网关、凭据预算池、原生 `vision`/`asr` 媒体、`register_skill` 可信工具、`MySQLCrew`）、双通道 Worker 与 Collector 引擎。
- `modules/`：按领域拆分 `models.py` / `service.py` / `router.py`（底座含 `access`/`auth`/`studio`/`models`/`files`/`runs`/`usage`/`system`/`collector`；Phase 2 扩展 `universe`/`sources`/`research`/`signals`/`scorecard`/`delivery`），新增业务表统一走 Alembic 迁移并在 `access/catalog.py` 注册权限。
- `workflows/`：注册于 `bootstrap.py` 的版本化工作流与采集插件。
- `skills/`：保留的长桥官方只读研究 Skills（供 Phase 2 港美股深研工作流加载）。
