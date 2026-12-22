"""内置巡检采集器（验证 Collector 调度、长桥二进制/技能就绪度与内网 RSSHub 健康状态）。"""

from __future__ import annotations

import shutil
from pathlib import Path

import httpx

from zhangzui.ai.collector import CollectorContext, CollectorOutcome, CollectorSpec


def _probe_environment(ctx: CollectorContext) -> CollectorOutcome:
    check_rsshub = bool(ctx.config.get("check_rsshub", False))
    lb_bin = ctx.settings.longbridge_bin
    lb_found = bool(shutil.which(lb_bin))
    skills_dir = Path(ctx.settings.skills_dir)
    skill_count = len(list(skills_dir.glob("*/SKILL.md"))) if skills_dir.is_dir() else 0

    metrics = {
        "longbridge_installed": lb_found,
        "skills_loaded": skill_count,
        "rsshub_checked": check_rsshub,
    }
    notes = [
        f"长桥 CLI: {'已就绪' if lb_found else '未安装'}",
        f"长桥 Skills: {skill_count} 个",
    ]

    if check_rsshub:
        url = str(ctx.config.get("rsshub_url") or ctx.settings.rsshub_base_url).rstrip("/") + "/healthz"
        try:
            resp = httpx.get(url, timeout=5.0, trust_env=False)
            resp.raise_for_status()
            metrics["rsshub_ok"] = True
            notes.append("内网 RSSHub: 正常")
        except Exception as exc:
            metrics["rsshub_ok"] = False
            return CollectorOutcome(
                status="warning",
                message=f"内网 RSSHub 巡检异常（{type(exc).__name__}）；" + " / ".join(notes),
                metrics=metrics,
            )

    return CollectorOutcome(status="ok", message=" / ".join(notes), metrics=metrics)


SYSTEM_PROBE_COLLECTOR = CollectorSpec(
    type="system_probe",
    name="数据源环境自检（长桥 / Skills / RSSHub）",
    description="定时检查容器内长桥 CLI、本地 Skills 目录及可选内网 RSSHub 连通性；Phase 2 将同口径扩展 X / 财报 / 加密采集器。",
    default_interval_seconds=300,
    handler=_probe_environment,
)
