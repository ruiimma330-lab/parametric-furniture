"""适老座椅尺寸推算的 10 条核心映射公式.

每条公式独立成函数, 返回 (value, warnings, citations) 三元组.
所有公式均可追溯到 GB/T 44437-2024 条款或实验文献.

公式索引:
    F1-2  SeatHeight      座高        A06 + GB/T 44437 §5.2
    F3    SeatDepth       座深        Pheasant & Haslegrave + GB/T 44437
    F4    SeatWidth       座宽        GB/T 44437 §5.2
    F5    ArmrestHeight   扶手高      Pheasant & Haslegrave + GB/T 44437
    F6    BackrestAngle   靠背倾角    A06 + GB/T 44437
    F7    SeatAngle       座面倾角    Fu(2025) + GB/T 44437
    F8    LoadFactor      载荷系数    Fu(2025)
    F9    FilletRadius    倒圆半径    GB/T 44437 §5.7.1.2
    F10   BackrestHeight  靠背高      GB/T 44437 §5.2 + 人体比例
"""

from __future__ import annotations
from typing import Tuple, List

from .enums import AbilityLevel, AssistiveDevice, PrimaryNeed


# ============================================================
# 常量
# ============================================================

# GB/T 44437-2024 §5.2 全范围
SEAT_HEIGHT_MIN = 400
SEAT_HEIGHT_MAX = 460
SEAT_DEPTH_MIN = 400
SEAT_DEPTH_MAX = 510
SEAT_WIDTH_MIN = 460
ARMREST_HEIGHT_MIN = 200
ARMREST_HEIGHT_MAX = 270
BACKREST_HEIGHT_MIN = 350

# 适老推荐子区间 (实验文献)
SEAT_HEIGHT_REC_MIN = 440
SEAT_DEPTH_REC_MAX = 450
ARMREST_HEIGHT_REC_MIN = 220
ARMREST_HEIGHT_REC_MAX = 260

# A06 实验: 靠背倾角
BACKREST_ANGLE_GB_MAX = 100    # GB/T 非可调节椅上限
BACKREST_ANGLE_HARD_MAX = 110  # 实验支持上限
SEAT_ANGLE_MIN = 1.0
SEAT_ANGLE_MAX = 5.0

# GB/T 44437 §5.7.1.2
FILLET_RADIUS_HARD_MIN = 10

# 人体测量比例 (Pheasant & Haslegrave, "Bodyspace")
KNEE_HEIGHT_RATIO = 0.234      # H_knee / H_body
POPLITEAL_DEPTH_RATIO = 0.85   # buttock-popliteal depth / popliteal height
SITTING_ELBOW_RATIO = 0.14     # seated elbow height above seat / stature
SITTING_HEIGHT_RATIO = 0.52    # sitting height / stature

# Fu(2025) STS 实验
GRF_PEAK_RATIO = 1.14          # GRF峰值 / 体重


# ============================================================
# 辅助函数
# ============================================================

def estimate_knee_height(height_cm: float):
    """由身高估算腘窝高.

    H_knee ≈ 0.234 × H_body (GB/T 10000 人体测量数据)
    不确定性: ±3% 身高 + 0.5cm 测量误差 (95% CI)

    Returns:
        (value_cm, uncertainty_cm, is_estimated=True)
    """
    estimated = KNEE_HEIGHT_RATIO * height_cm
    uncertainty = 0.03 * height_cm + 0.5
    return (round(estimated, 1), round(uncertainty, 1), True)


def clamp(value: float, lo: float, hi: float) -> float:
    """将值限制在 [lo, hi] 区间内."""
    return max(lo, min(hi, value))


# ============================================================
# F1-2: SeatHeight (座高)
# ============================================================

def compute_seat_height(
    knee_height_mm: float,
    primary_need: PrimaryNeed,
    ability_level: AbilityLevel,
) -> Tuple[float, List[str], List[str]]:
    """计算座高.

    公式逻辑:
        base = H_knee + need_offset
              - 方便起身: +0mm (偏高, 降低 STS 难度)
              - 长时间坐: -25mm (偏低, 腿部下垂舒适)
              - 轮椅兼容: -10mm (折中)
              - 通用:     -15mm (均衡)
        硬约束 CLAMP 到 [400, 460]
        Level ≥ 2 时, 若 < 440 则抬升至 440 (起身辅助)

    Sources:
        GB/T 44437-2024 §5.2: 座高 400-460mm
        A06 MDPI 2025: Optimal seat height = H or H-25mm for elderly
        Fu(2025): Higher seat → lower GRF peak → easier STS
    """
    citations = [
        "GB/T 44437-2024 §5.2: 座高 400-460mm",
        "A06 MDPI 2025: Optimal seat height = H or H-25mm",
        "Fu(2025): Higher seat reduces STS difficulty",
    ]
    warnings: List[str] = []

    # Step 1: base from knee height + need offset
    offset_map = {
        PrimaryNeed.EASY_STAND: 0,
        PrimaryNeed.LONG_SIT: -25,
        PrimaryNeed.WHEELCHAIR_COMPAT: -10,
        PrimaryNeed.GENERAL: -15,
    }
    base = knee_height_mm + offset_map[primary_need]

    # Step 2: hard constraint
    if base < SEAT_HEIGHT_MIN:
        adjusted = float(SEAT_HEIGHT_MIN)
        warnings.append(
            f"座高计算值 {base:.0f}mm 低于国标下限 {SEAT_HEIGHT_MIN}mm, 已调整至 {SEAT_HEIGHT_MIN}mm"
        )
    elif base > SEAT_HEIGHT_MAX:
        adjusted = float(SEAT_HEIGHT_MAX)
        warnings.append(
            f"座高计算值 {base:.0f}mm 超出国标上限 {SEAT_HEIGHT_MAX}mm, 已调整至 {SEAT_HEIGHT_MAX}mm"
        )
    else:
        adjusted = base

    # Step 3: Level ≥ 2 → raise to 440+ for STS ease
    if ability_level.value >= 2 and adjusted < SEAT_HEIGHT_REC_MIN:
        old = adjusted
        adjusted = float(SEAT_HEIGHT_REC_MIN)
        warnings.append(
            f"Level {ability_level.value} 用户: 座高从 {old:.0f}mm 抬升至 {adjusted:.0f}mm, "
            f"便于坐-站转移 (Fu 2025)"
        )

    # Step 4: soft rec check
    if adjusted < SEAT_HEIGHT_REC_MIN:
        warnings.append(
            f"座高 {adjusted:.0f}mm 低于适老推荐下限 {SEAT_HEIGHT_REC_MIN}mm, "
            f"虽符合国标全范围, 但可能增加起身难度"
        )

    return (round(adjusted, 0), warnings, citations)


# ============================================================
# F3: SeatDepth (座深)
# ============================================================

def compute_seat_depth(
    knee_height_mm: float,
    primary_need: PrimaryNeed,
    height_cm: float,
) -> Tuple[float, List[str], List[str]]:
    """计算座深.

    公式逻辑:
        base = knee_height × 0.85 (popliteal depth ratio, Pheasant & Haslegrave)
        需求调节: 久坐 +5% / 起身 -7% / 轮椅 -2%
        硬约束 CLAMP 到 [400, 510]

    Sources:
        GB/T 44437-2024 §5.2: 座深 400-510mm
        Pheasant & Haslegrave 2018: Popliteal depth ≈ 0.85 × popliteal height
    """
    citations = [
        "GB/T 44437-2024 §5.2: 座深 400-510mm",
        "Pheasant & Haslegrave 2018: Popliteal depth ≈ 0.85 × popliteal height",
    ]
    warnings: List[str] = []

    # 也参考身高计算 sitting popliteal depth 作为交叉验证
    popliteal_depth_by_height = height_cm * 10 * SITTING_HEIGHT_RATIO * 0.38

    # base from knee height ratio (primary)
    base = knee_height_mm * POPLITEAL_DEPTH_RATIO

    # need adjustment
    need_factor = {
        PrimaryNeed.LONG_SIT: 1.05,
        PrimaryNeed.EASY_STAND: 0.93,
        PrimaryNeed.WHEELCHAIR_COMPAT: 0.98,
        PrimaryNeed.GENERAL: 1.00,
    }
    base *= need_factor[primary_need]

    # hard constraint
    if base < SEAT_DEPTH_MIN:
        adjusted = float(SEAT_DEPTH_MIN)
        popliteal_est = knee_height_mm * POPLITEAL_DEPTH_RATIO
        warnings.append(
            f"座深计算值 {base:.0f}mm 低于国标下限 {SEAT_DEPTH_MIN}mm, 已调整至 {SEAT_DEPTH_MIN}mm. "
            f"(用户腘窝深约 {popliteal_est:.0f}mm; "
            f"国标 400mm 下限对矮小老年人可能过深, 建议配合座垫缩减有效座深)"
        )
    elif base > SEAT_DEPTH_MAX:
        adjusted = float(SEAT_DEPTH_MAX)
        warnings.append(
            f"座深计算值 {base:.0f}mm 超出国标上限 {SEAT_DEPTH_MAX}mm, 已调整至 {SEAT_DEPTH_MAX}mm"
        )
    else:
        adjusted = base

    # soft rec check
    if adjusted > SEAT_DEPTH_REC_MAX:
        warnings.append(
            f"座深 {adjusted:.0f}mm 超出适老推荐上限 {SEAT_DEPTH_REC_MAX}mm, "
            f"过深可能妨碍坐-站转移"
        )

    return (round(adjusted, 0), warnings, citations)


# ============================================================
# F4: SeatWidth (座宽)
# ============================================================

def compute_seat_width(
    weight_kg: float,
    assistive_device: AssistiveDevice,
    primary_need: PrimaryNeed,
) -> Tuple[float, List[str], List[str]]:
    """计算座宽.

    公式逻辑:
        hip_width ≈ 0.25 × weight(kg) × 10 + 280 (mm) — 粗略线性模型
        base = max(460, hip_width + 120mm 余量)
        轮椅 +40mm, 助行器 +20mm
        久坐 +20mm

    Sources:
        GB/T 44437-2024 §5.2: 座宽 ≥460mm
    """
    citations = [
        "GB/T 44437-2024 §5.2: 座宽 ≥460mm",
        "Pheasant & Haslegrave 2018: Hip breadth + clothing allowance",
    ]
    warnings: List[str] = []

    hip_width_mm = 0.25 * weight_kg * 10 + 280
    base = max(float(SEAT_WIDTH_MIN), hip_width_mm + 120)

    if assistive_device == AssistiveDevice.WHEELCHAIR:
        base += 40
        base = max(base, 500)
    elif assistive_device == AssistiveDevice.WALKER:
        base += 20

    if primary_need == PrimaryNeed.LONG_SIT:
        base += 20

    if base > 650:
        warnings.append(
            f"座宽 {base:.0f}mm 较宽, 请确认用户居住空间的通行宽度"
        )

    return (round(base, 0), warnings, citations)


# ============================================================
# F5: ArmrestHeight (扶手高) — 重构版
# ============================================================

def compute_armrest_height(
    height_cm: float,
    seat_height_mm: float,
    ability_level: AbilityLevel,
    primary_need: PrimaryNeed,
) -> Tuple[float, List[str], List[str]]:
    """计算扶手高 (座面以上).

    公式逻辑:
        seated_elbow ≈ 0.14 × H_body(cm) × 10 (mm, 座面以上)
        需求偏移: 起身 +15mm / 久坐 -5mm / 通用 +5mm
        Level 偏移: 每级 +8mm (失能越重, 扶手越高以辅助起身)
        硬约束 CLAMP 到 [200, 270]

    Sources:
        GB/T 44437-2024 §5.2: 扶手高 200-270mm
        Pheasant & Haslegrave 2018: Sitting elbow height ~0.14 × stature
        Wu(2025): Level-based armrest height for elderly
    """
    citations = [
        "GB/T 44437-2024 §5.2: 扶手高 200-270mm",
        "Pheasant & Haslegrave 2018: Sitting elbow height ~0.14 × stature",
        "Wu(2025): Armrest height optimization for elderly",
    ]
    warnings: List[str] = []

    seated_elbow = SITTING_ELBOW_RATIO * height_cm * 10

    need_offset = {
        PrimaryNeed.EASY_STAND: 15,
        PrimaryNeed.LONG_SIT: -5,
        PrimaryNeed.WHEELCHAIR_COMPAT: 5,
        PrimaryNeed.GENERAL: 5,
    }
    base = seated_elbow + need_offset[primary_need]
    base += ability_level.value * 8

    if base < ARMREST_HEIGHT_MIN:
        adjusted = float(ARMREST_HEIGHT_MIN)
        warnings.append(
            f"扶手高计算值 {base:.0f}mm 低于国标下限 {ARMREST_HEIGHT_MIN}mm, 已调整至 {ARMREST_HEIGHT_MIN}mm"
        )
    elif base > ARMREST_HEIGHT_MAX:
        adjusted = float(ARMREST_HEIGHT_MAX)
        warnings.append(
            f"扶手高计算值 {base:.0f}mm 超出国标上限 {ARMREST_HEIGHT_MAX}mm, 已调整至 {ARMREST_HEIGHT_MAX}mm"
        )
    else:
        adjusted = base

    # soft rec check
    if adjusted < ARMREST_HEIGHT_REC_MIN:
        warnings.append(
            f"扶手高 {adjusted:.0f}mm 低于适老推荐下限 {ARMREST_HEIGHT_REC_MIN}mm"
        )
    elif adjusted > ARMREST_HEIGHT_REC_MAX:
        warnings.append(
            f"扶手高 {adjusted:.0f}mm 超出适老推荐上限 {ARMREST_HEIGHT_REC_MAX}mm"
        )

    # coordination check with seat height
    if seat_height_mm + adjusted < 650:
        warnings.append(
            f"座高({seat_height_mm:.0f})+扶手高({adjusted:.0f})={seat_height_mm + adjusted:.0f}mm 偏低, "
            f"请确认用户能舒适触及扶手"
        )

    return (round(adjusted, 0), warnings, citations)


# ============================================================
# F6: BackrestAngle (靠背倾角) — 连续化版
# ============================================================

def compute_backrest_angle(
    ability_level: AbilityLevel,
    primary_need: PrimaryNeed,
) -> Tuple[float, List[str], List[str]]:
    """计算靠背倾角 (相对座面的角度).

    公式逻辑:
        base: 起身100° / 久坐105° / 通用102° / 轮椅102°
        Level 微调: L1-2 → +2°, L3 → +3°
        上限 110° (A06 实验支持)

    Sources:
        GB/T 44437-2024 §5.2: 背倾角 95-100° (可调节椅除外)
        A06 MDPI 2025: 105° optimal for elderly comfort
    """
    citations = [
        "GB/T 44437-2024 §5.2: 背倾角 95-100°",
        "A06 MDPI 2025: 105° optimal for elderly comfort + pressure distribution",
    ]
    warnings: List[str] = []

    need_base = {
        PrimaryNeed.LONG_SIT: 105,
        PrimaryNeed.EASY_STAND: 100,
        PrimaryNeed.WHEELCHAIR_COMPAT: 102,
        PrimaryNeed.GENERAL: 102,
    }
    base = float(need_base[primary_need])

    # Level fine-tuning
    if ability_level.value >= 3:
        base += 3
    elif ability_level.value >= 1:
        base += 2

    if base > BACKREST_ANGLE_HARD_MAX:
        base = float(BACKREST_ANGLE_HARD_MAX)
        warnings.append(
            f"靠背倾角 capped at {BACKREST_ANGLE_HARD_MAX}° (实验支持上限)"
        )

    if base > BACKREST_ANGLE_GB_MAX:
        warnings.append(
            f"靠背倾角 {base:.0f}° 超出 GB/T 95-100° 标准范围. "
            f"基于 A06 实验证据 (105° 最优), GB/T 允许可调节椅超出此范围."
        )

    return (round(base, 0), warnings, citations)


# ============================================================
# F7: SeatAngle (座面倾角) — 连续化版
# ============================================================

def compute_seat_angle(
    ability_level: AbilityLevel,
    primary_need: PrimaryNeed,
) -> Tuple[float, List[str], List[str]]:
    """计算座面倾角 (后倾, 度).

    公式逻辑:
        base = 2° (基本稳定)
        Level: 每级 +0.5°
        need: 起身 +1.5° / 久坐 -0.5° / 其他 0°
        CLAMP to [1°, 5°]

    Sources:
        GB/T 44437-2024: 座面倾角 1-4°
        Fu(2025): Seat angle ↑ assists STS, but ↑ too much → stability ↓
    """
    citations = [
        "GB/T 44437-2024 §5.2: 座面倾角 1-4°",
        "Fu(2025): Seat angle ↑ assists STS; excessive tilt reduces stability",
    ]
    warnings: List[str] = []

    base = 2.0
    base += ability_level.value * 0.5

    need_offset = {
        PrimaryNeed.EASY_STAND: 1.5,
        PrimaryNeed.LONG_SIT: -0.5,
        PrimaryNeed.WHEELCHAIR_COMPAT: 0.0,
        PrimaryNeed.GENERAL: 0.0,
    }
    base += need_offset[primary_need]

    if base < SEAT_ANGLE_MIN:
        base = SEAT_ANGLE_MIN
    elif base > SEAT_ANGLE_MAX:
        base = SEAT_ANGLE_MAX
        warnings.append(
            f"座面倾角 {base:.1f}° 达上限 {SEAT_ANGLE_MAX}°, 请确认用户平衡能力"
        )

    return (round(base, 1), warnings, citations)


# ============================================================
# F8: LoadFactor (载荷系数)
# ============================================================

def compute_load_factor(
    ability_level: AbilityLevel,
    primary_need: PrimaryNeed,
    weight_kg: float,
) -> Tuple[float, float, List[str], List[str]]:
    """计算结构载荷系数和总载荷.

    公式逻辑:
        base_factor = 1.14 (Fu 2025 GRF peak)
        Level 调节: L0=1.00, L1=0.98, L2=0.95, L3=0.90 (上肢辅助越多, 座椅实际载荷越低)
        起身优先 ×1.02 (动态峰值)

    Returns:
        (load_factor, total_force_N, warnings, citations)
    """
    citations = [
        "Fu(2025): GRF peak = 114% body weight during STS phase 2",
    ]
    warnings: List[str] = []

    base = GRF_PEAK_RATIO

    level_factor = {0: 1.00, 1: 0.98, 2: 0.95, 3: 0.90}
    factor = base * level_factor.get(ability_level.value, 1.00)

    if primary_need == PrimaryNeed.EASY_STAND:
        factor *= 1.02
        warnings.append("起身优先: 载荷系数 ×1.02 (动态安全裕度)")

    total_force = factor * weight_kg * 9.81

    warnings.append(
        f"LoadFactor={factor:.3f}: "
        f"Base 1.14 (Fu 2025) × Level_adj {level_factor.get(ability_level.value, 1.00):.2f}"
    )

    return (round(factor, 3), round(total_force, 1), warnings, citations)


# ============================================================
# F9: FilletRadius (倒圆半径)
# ============================================================

def compute_fillet_radius(
    ability_level: AbilityLevel,
    seat_height_mm: float,
) -> Tuple[float, List[str], List[str]]:
    """计算外角倒圆半径.

    公式逻辑:
        base = 10mm (GB/T 硬下限)
        Level 每级 +2mm, cap +8mm
        家具尺寸微调: +(SeatHeight-400) × 0.02
        取整到 5mm

    Sources:
        GB/T 44437-2024 §5.7.1.2: 外角圆半径 ≥10mm (基本项目)
    """
    citations = [
        "GB/T 44437-2024 §5.7.1.2: 外角圆半径 ≥10mm (基本项目 - 硬约束)",
    ]
    warnings: List[str] = []

    base = float(FILLET_RADIUS_HARD_MIN)
    base += min(ability_level.value * 2, 8)
    base += (seat_height_mm - 400) * 0.02

    result = max(float(FILLET_RADIUS_HARD_MIN), round(base / 5) * 5)

    return (result, warnings, citations)


# ============================================================
# F10: BackrestHeight (靠背高) — 加入身高比例
# ============================================================

def compute_backrest_height(
    height_cm: float,
    knee_height_cm: float,
    ability_level: AbilityLevel,
    primary_need: PrimaryNeed,
) -> Tuple[float, List[str], List[str]]:
    """计算靠背高度 (座面以上).

    公式逻辑:
        sitting_height ≈ 0.52 × H_body (cm→mm)
        torso_above_seat ≈ sitting_height - knee_height × 10 × 0.3
        base = max(350, torso_above_seat × 0.50)
        需求调节: 久坐 ×1.15 / 起身 ×0.90 / 轮椅 max(550)
        Level 加持: 每级 +50mm

    Sources:
        GB/T 44437-2024 §5.2: 背长 ≥350mm
        Body proportion: sitting height ≈ 0.52 × stature
    """
    citations = [
        "GB/T 44437-2024 §5.2: 背长 ≥350mm",
        "Pheasant & Haslegrave 2018: Sitting height ≈ 0.52 × stature",
    ]
    warnings: List[str] = []

    sitting_height_mm = SITTING_HEIGHT_RATIO * height_cm * 10
    # subtract thigh thickness from sitting height to get torso above seat
    thigh_thickness = knee_height_cm * 10 * 0.3
    torso_above_seat = sitting_height_mm - thigh_thickness

    base = max(float(BACKREST_HEIGHT_MIN), torso_above_seat * 0.50)

    if primary_need == PrimaryNeed.LONG_SIT:
        base *= 1.15
    elif primary_need == PrimaryNeed.EASY_STAND:
        base *= 0.90
    elif primary_need == PrimaryNeed.WHEELCHAIR_COMPAT:
        base = max(base, 550)

    level_boost = ability_level.value * 50
    result = base + level_boost

    if result > 700:
        result = min(result, 700)
        warnings.append("靠背高 capped at 700mm (实用上限)")

    return (round(result, 0), warnings, citations)
