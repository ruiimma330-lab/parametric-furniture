"""elderly_furniture_engine — 基于 GB/T 44437-2024 的适老家具尺寸推算引擎.

Usage:
    from elderly_furniture_engine import compute_all, ElderlyBodyData
    from elderly_furniture_engine.enums import AbilityLevel, PrimaryNeed

    data = ElderlyBodyData(
        height_cm=165, weight_kg=65,
        ability_level=AbilityLevel.LEVEL_0,
        primary_need=PrimaryNeed.LONG_SIT,
    )
    result = compute_all(data)
    print(result.dimensions)
"""

from .calculator import compute_all
from .schemas import (
    ElderlyBodyData,
    FurnitureDimensions,
    ComputationResult,
    ComputationTrace,
    ConstraintResult,
    KneeHeightEstimate,
)
from .presets import get_preset, LEVEL_PRESETS

__all__ = [
    "compute_all",
    "ElderlyBodyData",
    "FurnitureDimensions",
    "ComputationResult",
    "ComputationTrace",
    "ConstraintResult",
    "KneeHeightEstimate",
    "get_preset",
    "LEVEL_PRESETS",
]
