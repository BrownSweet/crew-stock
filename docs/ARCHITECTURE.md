# 张嘴（Zhangzui）架构蓝图：Phase 1 底座与 Phase 2 业务适配

## 1. Phase 1（已完成）—— 基础框架清单

| 层级 | 模块 / 文件 | 职责与能力 |
|---|---|---|
| 核心与配置 | `src/zhangzui/core/` | `pydantic-settings` 强校验、Fernet 密钥加密、Argon2 密码哈希、JSON 结构化日志 |
| 数据库与迁移 | `src/zhangzui/db/`、`alembic/versions/0001_*` | 全新 13 张规范关系表（零旧库兼容包袱），支持 MySQL 8 生产与 SQLite 离线单测 |
| 多模态模型中心 | `src/zhangzui/ai/provider.py`、`modules/models/`、`modules/usage/` | 任意 OpenAI 兼容商、加密密钥、4 能力槽位（`fast_signal`/`vision_parse`/`deep_research`/`valuation_plan`）、视觉消息、DeepSeek 关闭思考模式与 Token 成本核算 |
| 双通道执行引擎 | `src/zhangzui/ai/worker.py`、`ai/crew_storage.py`、`ai/registry.py` | `fast` 低延迟直调通道 ∥ `deep` `spawn` 子进程隔离 CrewAI 1.15.30（`MySQLCrew` 零 SQLite 写入）+ SSE 实时进度 |
| 定时采集引擎 | `src/zhangzui/ai/collector.py`、`modules/collector/` | 独立进程租约、`CollectorRegistry` 插件机制、指数退避、静默断流告警与手动触发 |
| 多角色邀请认证 | `src/zhangzui/modules/auth/` | `admin`/`member`/`viewer` 角色、邀请码签发/撤销、预留 `plan_tier` 字段 |
| 文件资料库 | `src/zhangzui/modules/files/` | TXT/MD/CSV/JSON/HTML/PDF（支持扫描件 + `pypdfium2` 页渲染）/DOCX/XLSX/图片 + SHA-256 去重指纹 |
| 前端与部署 | `web/`、`Dockerfile`、`docker/`、`compose.yaml` | Vue 3 + TS + Element Plus + 4 进程 `supervisord` + `VITE_BASE_PATH` 子路径 + 可选内网 RSSHub/Redis |

## 2. Phase 2（下一步业务适配接入点）

在 `src/zhangzui/modules/` 与 `src/zhangzui/workflows/` 中直接插拔 6 个业务模块，无需改动 Phase 1 底座：

1. **`modules/universe`**：统一多市场标的池（美股 `NVDA.US` / 港股 `700.HK` / 加密 `BTCUSDT` / 币股联动映射）。
2. **`modules/sources` + `CollectorRegistry` 插件**：
   - `rsshub_x`：拉取内网 RSSHub X List + `fxtwitter` 长文补抓 + 静默空包告警；
   - `longbridge_fundamentals`：移植 `main` 分支长桥 18 项白名单采集与差异对比 + 免费 SEC EDGAR；
   - `crypto_market`：Bitget / Binance 公共 K 线、资金费率、OI、多空比与纯 Python 技术指标。
3. **`modules/research` + `WorkflowRegistry` 插件**：
   - 快引擎（`fast`）：X 大 V 推文/长文/配图与加密异动 5–10 秒结构化拆解；
   - 慢引擎（`deep`）：移植 `main` 分支 `discovery.py` 防幻觉逐字/口径校验 + `decisions.py` `EPS×PE` 估值约束 + `skills/` 长桥 4 技能。
4. **`modules/signals`**：统一「张嘴信号卡」（方向、3 句核心依据、参考区间、失效红线、逐字原文下钻、同标的 24h 多源共振）。
5. **`modules/scorecard`**：事前冻结快照 + `collector` 自动按真实行情结算 `1h/4h/24h`（加密）与 `1d/5d/20d`（港美股）胜率、MFE/MAE。
6. **`modules/delivery`**：签名 Webhook 直连 `jiami` 喂饭工作台 + Telegram 频道 / Discord 卡片分发。
