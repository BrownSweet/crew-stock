"""应用组合根：唯一集中注册工作流与定时采集器的位置。"""

from zhangzui.ai.collector import CollectorRegistry
from zhangzui.ai.registry import Registry


def build_registry() -> Registry:
    from zhangzui.workflows.deep_research import DEEP_RESEARCH_WORKFLOW
    from zhangzui.workflows.fast_signal import FAST_SIGNAL_WORKFLOW

    registry = Registry()
    registry.register(FAST_SIGNAL_WORKFLOW)
    registry.register(DEEP_RESEARCH_WORKFLOW)
    return registry


def build_collector_registry() -> CollectorRegistry:
    from zhangzui.workflows.builtin_collectors import SYSTEM_PROBE_COLLECTOR

    registry = CollectorRegistry()
    registry.register(SYSTEM_PROBE_COLLECTOR)
    return registry
