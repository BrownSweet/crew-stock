"""标准模型能力槽位定义（4 槽位路由，兼容后续 Phase 2 扩展）。"""

from dataclasses import dataclass


@dataclass(frozen=True)
class ModelPurposeSpec:
    id: str
    name: str
    description: str
    requires_vision: bool = False
    recommended_queue: str = "fast"


MODEL_PURPOSES: tuple[ModelPurposeSpec, ...] = (
    ModelPurposeSpec(
        id="fast_signal",
        name="快筛与信号提取",
        description="用于 X 大 V 推文、加密异动快评与快速结构化提取（低延迟、低成本）",
        requires_vision=False,
        recommended_queue="fast",
    ),
    ModelPurposeSpec(
        id="vision_parse",
        name="图表与财报视觉解析",
        description="用于 K 线画线截图、财报扫描 PDF 页面与图表数据多模态读取",
        requires_vision=True,
        recommended_queue="fast",
    ),
    ModelPurposeSpec(
        id="deep_research",
        name="深度投研与财报分析",
        description="用于 CrewAI 多步公司研究、财报三表与电话会综合整理（强推理、长输出）",
        requires_vision=False,
        recommended_queue="deep",
    ),
    ModelPurposeSpec(
        id="valuation_plan",
        name="估值区间与风控校验",
        description="用于 EPS×PE 情景估值、参考价位与逻辑失效条件结构化生成",
        requires_vision=False,
        recommended_queue="deep",
    ),
)

VALID_PURPOSES: frozenset[str] = frozenset(item.id for item in MODEL_PURPOSES)


def purpose_catalog() -> list[dict]:
    return [
        {
            "id": item.id,
            "name": item.name,
            "description": item.description,
            "requires_vision": item.requires_vision,
            "recommended_queue": item.recommended_queue,
        }
        for item in MODEL_PURPOSES
    ]
