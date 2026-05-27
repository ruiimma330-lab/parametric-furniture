"""输入/输出数据结构定义.

兼容性说明：
    GhPython (IronPython 2.7) 不支持 dataclasses 和 type hints。
    如需在 GH 中使用，将本文件中的 dataclass 替换为手动 __init__ 即可。
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, Dict, List, Any, Tuple

from .enums import AbilityLevel, AssistiveDevice, PrimaryNeed


@dataclass
class ElderlyBodyData:
    """老年人身体数据输入.

    Attributes:
        height_cm: 身高 (cm), 有效范围 130-200.
        weight_kg: 体重 (kg), 有效范围 30-150.
        ability_level: GB/T 44437 能力等级 0-4.
        knee_height_cm: 腘窝高 (cm), 可选; 缺失时由身高估算.
        assistive_device: 辅具类型.
        primary_need: 核心诉求.
    """

    height_cm: float
    weight_kg: float
    ability_level: AbilityLevel
    knee_height_cm: Optional[float] = None
    assistive_device: AssistiveDevice = AssistiveDevice.NONE
    primary_need: PrimaryNeed = PrimaryNeed.GENERAL

    def validate(self) -> List[str]:
        """校验输入合法性, 返回错误列表 (空列表 = 通过)."""
        errors = []
        if not (130 <= self.height_cm <= 200):
            errors.append(
                f"身高 {self.height_cm}cm 超出有效范围 [130, 200]"
            )
        if not (30 <= self.weight_kg <= 150):
            errors.append(
                f"体重 {self.weight_kg}kg 超出有效范围 [30, 150]"
            )
        if self.knee_height_cm is not None and not (25 <= self.knee_height_cm <= 60):
            errors.append(
                f"腘窝高 {self.knee_height_cm}cm 超出有效范围 [25, 60]"
            )
        if self.ability_level == AbilityLevel.LEVEL_4:
            errors.append(
                "Level 4 (完全失能) 适用照护型移位椅/床, 非标准座椅品类, 参数仅供参考"
            )
        return errors


@dataclass
class KneeHeightEstimate:
    """膝关节高估算结果, 含不确定性."""

    value_cm: float
    uncertainty_cm: float
    is_estimated: bool

    @property
    def value_mm(self) -> float:
        return self.value_cm * 10

    @property
    def uncertainty_mm(self) -> float:
        return self.uncertainty_cm * 10


@dataclass
class FurnitureDimensions:
    """适老座椅完整尺寸输出."""

    # 主要尺寸 (mm)
    seat_height_mm: float
    seat_depth_mm: float
    seat_width_mm: float
    armrest_height_mm: float
    backrest_height_mm: float

    # 角度 (°)
    backrest_angle_deg: float
    seat_angle_deg: float

    # 安全
    fillet_radius_mm: float

    # 结构
    load_factor: float
    estimated_load_n: float


@dataclass
class ConstraintResult:
    """单项约束检查结果."""

    param_name: str
    value: float
    status: str  # "pass" | "warn" | "fail"
    gb_clause: str
    message: str


@dataclass
class ComputationTrace:
    """单条公式的计算溯源."""

    formula_id: str
    formula_name: str
    input_values: Dict[str, float]
    intermediate_steps: List[Dict[str, Any]]
    final_value: float
    sources: List[str]
    warnings: List[str]


@dataclass
class ComputationResult:
    """完整计算结果."""

    input_data: ElderlyBodyData
    dimensions: FurnitureDimensions
    knee_height_source: KneeHeightEstimate
    traces: Dict[str, ComputationTrace]
    constraint_results: List[ConstraintResult]
    all_warnings: List[str]
    all_citations: List[str]
