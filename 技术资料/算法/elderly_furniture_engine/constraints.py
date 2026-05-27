"""GB/T 44437-2024 约束注册表 + 三层约束检查逻辑.

三层约束体系:
    HARD — GB/T 基本项目, 不满足 = FAIL
    SOFT — GB/T 一般项目, 不满足 = WARN
    REC  — 实验文献推荐子区间, 不满足 = INFO
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, List, Dict

from .schemas import ConstraintResult


@dataclass
class Constraint:
    """单条约束定义."""

    param_name: str
    constraint_type: str  # "hard" | "soft"
    gb_clause: str
    min_val: Optional[float] = None
    max_val: Optional[float] = None
    rec_min: Optional[float] = None
    rec_max: Optional[float] = None
    unit: str = "mm"
    description: str = ""


# GB/T 44437-2024 约束注册表
# 数据来源: A04 国标笔记 (PDF 提取) + 参数体系框架
CONSTRAINT_REGISTRY: List[Constraint] = [
    # === 椅类尺寸 (§5.2) ===
    Constraint(
        param_name="SeatHeight",
        constraint_type="hard",
        gb_clause="§5.2",
        min_val=400, max_val=460,
        rec_min=440, rec_max=460,
        description="座高: GB/T 全范围 400-460mm; 适老推荐 440-460mm (A06 MDPI 2025)",
    ),
    Constraint(
        param_name="SeatDepth",
        constraint_type="hard",
        gb_clause="§5.2",
        min_val=400, max_val=510,
        rec_min=380, rec_max=450,
        description="座深: GB/T 全范围 400-510mm; 老年人推荐 ≤450mm (Pheasant & Haslegrave)",
    ),
    Constraint(
        param_name="SeatWidth",
        constraint_type="hard",
        gb_clause="§5.2",
        min_val=460, max_val=None,
        rec_min=None, rec_max=650,
        description="座宽: ≥460mm",
    ),
    Constraint(
        param_name="ArmrestHeight",
        constraint_type="hard",
        gb_clause="§5.2",
        min_val=200, max_val=270,
        rec_min=220, rec_max=260,
        description="扶手高: GB/T 200-270mm; 适老推荐 220-260mm",
    ),
    Constraint(
        param_name="BackrestHeight",
        constraint_type="soft",
        gb_clause="§5.2",
        min_val=350, max_val=None,
        rec_min=None, rec_max=700,
        description="背长: ≥350mm",
    ),
    Constraint(
        param_name="BackrestAngle",
        constraint_type="soft",
        gb_clause="§5.2",
        min_val=95, max_val=100,
        rec_min=None, rec_max=110,
        unit="°",
        description="背倾角: GB/T 95-100° (可调节椅除外); 实验最优 105° (A06)",
    ),
    Constraint(
        param_name="SeatAngle",
        constraint_type="soft",
        gb_clause="§5.2",
        min_val=1, max_val=4,
        rec_min=None, rec_max=5,
        unit="°",
        description="座面倾角: 1-4°; 起身辅助可至 5°",
    ),

    # === 安全要求 (§5.7) ===
    Constraint(
        param_name="FilletRadius",
        constraint_type="hard",
        gb_clause="§5.7.1.2",
        min_val=10, max_val=None,
        description="外角圆半径: ≥10mm (基本项目)",
    ),

    # === 把手/抓握杆 (§5.2, Level ≥1) ===
    Constraint(
        param_name="ArmrestDiameter",
        constraint_type="hard",
        gb_clause="§5.2",
        min_val=30, max_val=40,
        description="扶手/抓握杆直径: 30-40mm",
    ),
]


def _find_constraint(param_name: str) -> Optional[Constraint]:
    """在注册表中查找约束."""
    for c in CONSTRAINT_REGISTRY:
        if c.param_name == param_name:
            return c
    return None


def check_constraint(param_name: str, value: float) -> ConstraintResult:
    """对单个参数值执行三层约束检查.

    Args:
        param_name: 参数名 (如 "SeatHeight").
        value: 参数值.

    Returns:
        ConstraintResult with status "pass" | "warn" | "fail".
    """
    constraint = _find_constraint(param_name)
    if constraint is None:
        return ConstraintResult(
            param_name=param_name,
            value=value,
            status="pass",
            gb_clause="",
            message="(无注册约束)",
        )

    messages: List[str] = []
    status = "pass"
    clause = constraint.gb_clause
    unit = constraint.unit

    # --- Tier 1: GB/T 全范围检查 (hard/soft) ---
    if constraint.min_val is not None and value < constraint.min_val:
        if constraint.constraint_type == "hard":
            return ConstraintResult(
                param_name=param_name,
                value=value,
                status="fail",
                gb_clause=clause,
                message=(
                    f"{param_name}={value:.1f}{unit} < 下限 {constraint.min_val}{unit} "
                    f"(GB/T 44437 {clause}, {'基本项目' if constraint.constraint_type == 'hard' else '一般项目'})"
                ),
            )
        else:
            status = "warn"
            messages.append(
                f"低于 GB/T 推荐下限 {constraint.min_val}{unit}"
            )

    if constraint.max_val is not None and value > constraint.max_val:
        if constraint.constraint_type == "hard":
            return ConstraintResult(
                param_name=param_name,
                value=value,
                status="fail",
                gb_clause=clause,
                message=(
                    f"{param_name}={value:.1f}{unit} > 上限 {constraint.max_val}{unit} "
                    f"(GB/T 44437 {clause}, {'基本项目' if constraint.constraint_type == 'hard' else '一般项目'})"
                ),
            )
        else:
            # 特殊处理: BackrestAngle 超过 GB/T 100° 但有 A06 实验支撑
            if param_name == "BackrestAngle" and value <= 110:
                if status == "pass":
                    status = "warn"
                messages.append(
                    f"超出 GB/T {clause} 上限 {constraint.max_val}°, "
                    f"但基于 A06 MDPI 2025 实验证据 (105° 最优), "
                    f"GB/T 允许可调节椅超出此范围"
                )
            else:
                if status == "pass":
                    status = "warn"
                messages.append(
                    f"超出 GB/T {clause} 上限 {constraint.max_val}{unit}"
                )

    # --- Tier 2: 推荐子区间检查 (rec) ---
    if constraint.rec_min is not None and value < constraint.rec_min:
        if status == "pass":
            status = "warn"
        messages.append(
            f"低于适老推荐下限 {constraint.rec_min}{unit} "
            f"(实验文献最优区间)"
        )

    if constraint.rec_max is not None and value > constraint.rec_max:
        if status == "pass":
            status = "warn"
        messages.append(
            f"超出适老推荐上限 {constraint.rec_max}{unit}"
        )

    message = "; ".join(messages) if messages else "在推荐范围内"

    return ConstraintResult(
        param_name=param_name,
        value=value,
        status=status,
        gb_clause=clause,
        message=message,
    )


def check_all_constraints(dimensions: Dict[str, float]) -> List[ConstraintResult]:
    """对全部尺寸参数执行约束检查.

    Args:
        dimensions: 参数名 → 值的字典.

    Returns:
        每项参数的 ConstraintResult 列表.
    """
    results: List[ConstraintResult] = []
    for param_name, value in dimensions.items():
        # 映射 FurnitureDimensions 字段名到约束注册名
        constraint_name = _map_dimension_to_constraint(param_name)
        if constraint_name:
            results.append(check_constraint(constraint_name, value))
    return results


def _map_dimension_to_constraint(field_name: str) -> Optional[str]:
    """将 FurnitureDimensions 字段名映射到约束注册表中的参数名."""
    mapping = {
        "seat_height_mm": "SeatHeight",
        "seat_depth_mm": "SeatDepth",
        "seat_width_mm": "SeatWidth",
        "armrest_height_mm": "ArmrestHeight",
        "backrest_height_mm": "BackrestHeight",
        "backrest_angle_deg": "BackrestAngle",
        "seat_angle_deg": "SeatAngle",
        "fillet_radius_mm": "FilletRadius",
    }
    return mapping.get(field_name)


def has_failure(results: List[ConstraintResult]) -> bool:
    """检查是否有 FAIL 级别的约束违规."""
    return any(r.status == "fail" for r in results)


def get_failures(results: List[ConstraintResult]) -> List[ConstraintResult]:
    """提取所有 FAIL 级别的约束结果."""
    return [r for r in results if r.status == "fail"]


def get_warnings(results: List[ConstraintResult]) -> List[ConstraintResult]:
    """提取所有 WARN 级别的约束结果."""
    return [r for r in results if r.status == "warn"]
