# AGENTS.md

## 张嘴（Zhangzui）开发约定

- Python 3.12，CrewAI 固定 `1.15.30`；后端使用 `uv`，前端使用 `pnpm`（Node >= 20.19）。
- MySQL 8 是唯一生产状态事实源；新增表结构必须同步生成并核查 Alembic 迁移，严禁重新引入旧版 JSON 单表存储或 SQLite 运行时回退。
- 模型 API Key 必须经 Fernet 加密存入 `model_secrets`，日志、异常与运行快照中禁止输出明文密钥。
- 所有业务模型结构输出必须经 Pydantic 强校验；严禁将未核实外部资料或模型推测升级为已核实事实。
- 业务扩展模块放入 `src/zhangzui/modules/<domain>/`，工作流与采集器在 `src/zhangzui/bootstrap.py` 显式注册，不向 `core/` 耦合业务逻辑。
- 每次提交前须通过：`uv run ruff check .`、`uv run pytest`、`pnpm --dir web test`、`pnpm --dir web build`。
