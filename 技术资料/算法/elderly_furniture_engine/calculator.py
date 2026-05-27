"""主编排器: compute_all() — 按依赖顺序调用各公式, 汇总计算结果.

计算顺序 (处理跨参数依赖):
    1. 解析膝关节高 (实测 or 估算)
    2. SeatHeight     ← knee_height_mm, primary_need, ability_level
    3. SeatDepth      ← knee_height_mm, primary_need, height_cm
    4. SeatWidth      ← weight_kg, assistive_device, primary_need
    5. BackrestAngle  ← ability_level, primary_need
    6. SeatAngle      ← ability_level, primary_need
    7. ArmrestHeight  ← height_cm, seat_height(已知), ability_level, primary_need
    8. BackrestHeight ← height_cm, knee_height_cm, ability_level, primary_need
    9. LoadFactor     ← ability_level, primary_need, weight_kg
    10. FilletRadius  ← ability_level, seat_height(已知)
    11. 全量约束检查
    12. 组装 ComputationResult
"""

from __future__ import annotations
from typing import Optional, List

from .enums import AbilityLevel
from .schemas import (
    ElderlyBodyData,
    KneeHeightEstimate,
    FurnitureDimensions,
    ComputationTrace,
    ComputationResult,
)
from .constraints import check_all_constraints, has_failure, get_failures
from .formulas import (
    POPLITEAL_DEPTH_RATIO,
    estimate_knee_height,
    compute_seat_height,
    compute_seat_depth,
    compute_seat_width,
    compute_armrest_height,
    compute_backrest_angle,
    compute_seat_angle,
    compute_load_factor,
    compute_fillet_radius,
    compute_backrest_height,
)


def _resolve_knee_height(data: ElderlyBodyData) -> KneeHeightEstimate:
    """解析膝关节高: 有实测用实测, 无实测用身高估算."""
    if data.knee_height_cm is not None:
        return KneeHeightEstimate(
            value_cm=data.knee_height_cm,
            uncertainty_cm=0.5,  # 实测误差 ~0.5cm
            is_estimated=False,
        )
    est_cm, unc_cm, is_est = estimate_knee_height(data.height_cm)
    return KneeHeightEstimate(
        value_cm=est_cm,
        uncertainty_cm=unc_cm,
        is_estimated=is_est,
    )


def _make_trace(
    formula_id: str,
    formula_name: str,
    input_values: dict,
    steps: list,
    final_value: float,
    sources: list,
    warnings: list,
) -> ComputationTrace:
    return ComputationTrace(
        formula_id=formula_id,
        formula_name=formula_name,
        input_values=input_values,
        intermediate_steps=steps,
        final_value=final_value,
        sources=sources,
        warnings=warnings,
    )


def compute_all(data: ElderlyBodyData) -> ComputationResult:
    """主编排函数: 输入老年人体数据, 输出完整家具尺寸 + 溯源 + 约束检查.

    Args:
        data: 老年人身体数据 (ElderlyBodyData).

    Returns:
        ComputationResult: 含 dimensions, traces, constraint_results, warnings, citations.

    Raises:
        ValueError: 输入数据校验不通过.
    """
    # 输入校验
    errors = data.validate()
    if errors:
        raise ValueError("输入数据校验失败:\n" + "\n".join(f"  - {e}" for e in errors))

    traces: dict = {}
    all_warnings: List[str] = []
    all_citations: List[str] = []

    # ---- Step 1: 解析膝关节高 ----
    knee = _resolve_knee_height(data)
    knee_mm = knee.value_mm

    if knee.is_estimated:
        all_warnings.append(
            f"膝关节高由身高估算: {knee.value_cm}cm (±{knee.uncertainty_cm}cm), "
            f"不确定性将传播到座高(±{knee.uncertainty_mm:.0f}mm)和座深(±{knee.uncertainty_mm * POPLITEAL_DEPTH_RATIO:.0f}mm)"
        )

    # ---- Step 2: SeatHeight ----
    sh_val, sh_warn, sh_cite = compute_seat_height(
        knee_mm, data.primary_need, data.ability_level
    )
    traces["F1-2_SeatHeight"] = _make_trace(
        "F1-2", "座高",
        {"knee_height_mm": knee_mm, "primary_need": data.primary_need.label, "ability_level": data.ability_level.value},
        [{"step": "base_from_knee_height", "knee_height_mm": knee_mm}],
        sh_val, sh_cite, sh_warn,
    )
    all_warnings.extend(sh_warn)
    all_citations.extend(sh_cite)

    # ---- Step 3: SeatDepth ----
    sd_val, sd_warn, sd_cite = compute_seat_depth(
        knee_mm, data.primary_need, data.height_cm
    )
    traces["F3_SeatDepth"] = _make_trace(
        "F3", "座深",
        {"knee_height_mm": knee_mm, "primary_need": data.primary_need.label},
        [{"step": "popliteal_depth_ratio", "ratio": 0.85}],
        sd_val, sd_cite, sd_warn,
    )
    all_warnings.extend(sd_warn)
    all_citations.extend(sd_cite)

    # ---- Step 4: SeatWidth ----
    sw_val, sw_warn, sw_cite = compute_seat_width(
        data.weight_kg, data.assistive_device, data.primary_need
    )
    traces["F4_SeatWidth"] = _make_trace(
        "F4", "座宽",
        {"weight_kg": data.weight_kg, "assistive_device": data.assistive_device.label},
        [],
        sw_val, sw_cite, sw_warn,
    )
    all_warnings.extend(sw_warn)
    all_citations.extend(sw_cite)

    # ---- Step 5: BackrestAngle ----
    ba_val, ba_warn, ba_cite = compute_backrest_angle(
        data.ability_level, data.primary_need
    )
    traces["F6_BackrestAngle"] = _make_trace(
        "F6", "靠背倾角",
        {"ability_level": data.ability_level.value, "primary_need": data.primary_need.label},
        [],
        ba_val, ba_cite, ba_warn,
    )
    all_warnings.extend(ba_warn)
    all_citations.extend(ba_cite)

    # ---- Step 6: SeatAngle ----
    sa_val, sa_warn, sa_cite = compute_seat_angle(
        data.ability_level, data.primary_need
    )
    traces["F7_SeatAngle"] = _make_trace(
        "F7", "座面倾角",
        {"ability_level": data.ability_level.value, "primary_need": data.primary_need.label},
        [],
        sa_val, sa_cite, sa_warn,
    )
    all_warnings.extend(sa_warn)
    all_citations.extend(sa_cite)

    # ---- Step 7: ArmrestHeight ← depends on seat_height ----
    ah_val, ah_warn, ah_cite = compute_armrest_height(
        data.height_cm, sh_val, data.ability_level, data.primary_need
    )
    traces["F5_ArmrestHeight"] = _make_trace(
        "F5", "扶手高",
        {"height_cm": data.height_cm, "seat_height_mm": sh_val,
         "ability_level": data.ability_level.value, "primary_need": data.primary_need.label},
        [{"step": "seated_elbow_height", "ratio": 0.14, "value_mm": 0.14 * data.height_cm * 10}],
        ah_val, ah_cite, ah_warn,
    )
    all_warnings.extend(ah_warn)
    all_citations.extend(ah_cite)

    # ---- Step 8: BackrestHeight ----
    bh_val, bh_warn, bh_cite = compute_backrest_height(
        data.height_cm, knee.value_cm, data.ability_level, data.primary_need
    )
    traces["F10_BackrestHeight"] = _make_trace(
        "F10", "靠背高",
        {"height_cm": data.height_cm, "knee_height_cm": knee.value_cm,
         "ability_level": data.ability_level.value, "primary_need": data.primary_need.label},
        [],
        bh_val, bh_cite, bh_warn,
    )
    all_warnings.extend(bh_warn)
    all_citations.extend(bh_cite)

    # ---- Step 9: LoadFactor ----
    lf_val, lf_force, lf_warn, lf_cite = compute_load_factor(
        data.ability_level, data.primary_need, data.weight_kg
    )
    traces["F8_LoadFactor"] = _make_trace(
        "F8", "载荷系数",
        {"ability_level": data.ability_level.value, "primary_need": data.primary_need.label,
         "weight_kg": data.weight_kg},
        [{"step": "total_force_N", "value": lf_force}],
        lf_val, lf_cite, lf_warn,
    )
    all_warnings.extend(lf_warn)
    all_citations.extend(lf_cite)

    # ---- Step 10: FilletRadius ← depends on seat_height ----
    fr_val, fr_warn, fr_cite = compute_fillet_radius(
        data.ability_level, sh_val
    )
    traces["F9_FilletRadius"] = _make_trace(
        "F9", "倒圆半径",
        {"ability_level": data.ability_level.value, "seat_height_mm": sh_val},
        [],
        fr_val, fr_cite, fr_warn,
    )
    all_warnings.extend(fr_warn)
    all_citations.extend(fr_cite)

    # ---- Step 11: 组装 Dimensions ----
    dimensions = FurnitureDimensions(
        seat_height_mm=sh_val,
        seat_depth_mm=sd_val,
        seat_width_mm=sw_val,
        armrest_height_mm=ah_val,
        backrest_height_mm=bh_val,
        backrest_angle_deg=ba_val,
        seat_angle_deg=sa_val,
        fillet_radius_mm=fr_val,
        load_factor=lf_val,
        estimated_load_n=lf_force,
    )

    # ---- Step 12: 约束检查 ----
    dims_dict = {
        "seat_height_mm": sh_val,
        "seat_depth_mm": sd_val,
        "seat_width_mm": sw_val,
        "armrest_height_mm": ah_val,
        "backrest_height_mm": bh_val,
        "backrest_angle_deg": ba_val,
        "seat_angle_deg": sa_val,
        "fillet_radius_mm": fr_val,
    }
    constraint_results = check_all_constraints(dims_dict)

    # 约束检查的 FAIL 也加入 warnings
    for cr in constraint_results:
        if cr.status == "fail":
            all_warnings.append(f"[FAIL] {cr.message}")
        elif cr.status == "warn":
            all_warnings.append(f"[WARN] {cr.message}")

    return ComputationResult(
        input_data=data,
        dimensions=dimensions,
        knee_height_source=knee,
        traces=traces,
        constraint_results=constraint_results,
        all_warnings=all_warnings,
        all_citations=list(set(all_citations)),  # 去重
    )

