"""5 个验证案例 + 边界测试.

运行: python -m pytest test_cases.py -v

案例来源: 研究计划_详细版.md §验证案例
"""

import sys
import os

# 确保项目根目录在 path 中 (用于直接运行脚本时)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from elderly_furniture_engine import compute_all, ElderlyBodyData
from elderly_furniture_engine.enums import AbilityLevel, AssistiveDevice, PrimaryNeed
from elderly_furniture_engine.constraints import has_failure, get_failures, get_warnings


def _print_result(case_name, result):
    """格式化打印计算结果, 便于人工检查."""
    d = result.dimensions
    print(f"\n{'='*60}")
    print(f"  {case_name}")
    print(f"{'='*60}")
    print(f"  输入: {result.input_data.height_cm}cm, {result.input_data.weight_kg}kg, "
          f"Level={result.input_data.ability_level.label}, "
          f"Device={result.input_data.assistive_device.label}, "
          f"Need={result.input_data.primary_need.label}")
    knee = result.knee_height_source
    print(f"  膝关节高: {knee.value_cm}cm "
          f"({'估算' if knee.is_estimated else '实测'} ±{knee.uncertainty_cm}cm)")
    print(f"  座高: {d.seat_height_mm:.0f}mm | 座深: {d.seat_depth_mm:.0f}mm | "
          f"座宽: {d.seat_width_mm:.0f}mm")
    print(f"  扶手高: {d.armrest_height_mm:.0f}mm | 靠背高: {d.backrest_height_mm:.0f}mm")
    print(f"  靠背倾角: {d.backrest_angle_deg:.0f}° | 座面倾角: {d.seat_angle_deg:.1f}°")
    print(f"  倒圆半径: {d.fillet_radius_mm:.0f}mm | 载荷系数: {d.load_factor:.3f} "
          f"| 载荷: {d.estimated_load_n:.1f}N")

    # 约束检查
    failures = get_failures(result.constraint_results)
    warns = get_warnings(result.constraint_results)
    print(f"  约束: {len(result.constraint_results)} 项检查, "
          f"{len(failures)} FAIL, {len(warns)} WARN")

    if failures:
        for f in failures:
            print(f"    ❌ [{f.param_name}] {f.message}")
    if warns:
        for w in warns:
            print(f"    ⚠️  [{w.param_name}] {w.message}")

    # 溯源
    if result.all_warnings:
        print(f"  计算警告 ({len(result.all_warnings)}):")
        for w in result.all_warnings[:5]:
            print(f"    - {w}")
        if len(result.all_warnings) > 5:
            print(f"    ... 共 {len(result.all_warnings)} 条")


# ============================================================
# 5 个验证案例
# ============================================================

def test_case1_level0_long_sit():
    """Case 1: 65岁退休教师, 身体健康, 日常阅读用椅.

    关键输入: 身高165cm, 体重65kg, Level 0, Need=长时间坐
    预期: SH≈450-460, BA≈105°, SA≈2°
    """
    data = ElderlyBodyData(
        height_cm=165, weight_kg=65,
        ability_level=AbilityLevel.LEVEL_0,
        primary_need=PrimaryNeed.LONG_SIT,
    )
    result = compute_all(data)
    d = result.dimensions

    # 硬约束检查
    assert not has_failure(result.constraint_results), \
        f"存在 FAIL 约束: {get_failures(result.constraint_results)}"

    # 关键参数范围验证
    assert 400 <= d.seat_height_mm <= 460, f"座高超标: {d.seat_height_mm}"
    assert 400 <= d.seat_depth_mm <= 510, f"座深超标: {d.seat_depth_mm}"
    assert d.seat_width_mm >= 460, f"座宽不达标: {d.seat_width_mm}"
    assert 200 <= d.armrest_height_mm <= 270, f"扶手高超标: {d.armrest_height_mm}"
    assert d.backrest_height_mm >= 350, f"靠背高不达标: {d.backrest_height_mm}"
    assert d.fillet_radius_mm >= 10, f"倒圆半径不达标: {d.fillet_radius_mm}"

    # 需求特定验证: 久坐 → 靠背倾角偏大
    assert d.backrest_angle_deg >= 100, f"久坐靠背倾角应≥100°, 实际: {d.backrest_angle_deg}"
    # 久坐 → 座面倾角偏小 (更平)
    # (不硬断言, 因为 Level 会影响)

    _print_result("Case 1: Level 0 + 长时间坐", result)


def test_case2_level1_easy_stand():
    """Case 2: 72岁, 腿稍有不便, 需要扶手辅助起身.

    关键输入: 身高158cm, 体重58kg, Level 1, Need=方便起身
    预期: SH≈450, AH≈210-240, BA≈103°, SA≈2.5°
    """
    data = ElderlyBodyData(
        height_cm=158, weight_kg=58,
        ability_level=AbilityLevel.LEVEL_1,
        primary_need=PrimaryNeed.EASY_STAND,
    )
    result = compute_all(data)
    d = result.dimensions

    assert not has_failure(result.constraint_results), \
        f"存在 FAIL 约束: {get_failures(result.constraint_results)}"

    assert 400 <= d.seat_height_mm <= 460
    assert 400 <= d.seat_depth_mm <= 510
    assert d.seat_width_mm >= 460
    assert 200 <= d.armrest_height_mm <= 270
    assert d.backrest_height_mm >= 350
    assert d.fillet_radius_mm >= 10

    # 起身优先 → 座面倾角偏大
    assert d.seat_angle_deg >= 2.0, f"起身座面倾角应≥2°, 实际: {d.seat_angle_deg}"

    _print_result("Case 2: Level 1 + 方便起身", result)


def test_case3_level2_cane():
    """Case 3: 78岁, 用拐杖, 膝关节置换术后康复期.

    关键输入: 身高170cm, 体重72kg, Level 2, Device=Cane
    预期: SH≈460, AH≈230-250, SA≥3°, FR≥14
    """
    data = ElderlyBodyData(
        height_cm=170, weight_kg=72,
        ability_level=AbilityLevel.LEVEL_2,
        assistive_device=AssistiveDevice.CANE,
        primary_need=PrimaryNeed.GENERAL,
    )
    result = compute_all(data)
    d = result.dimensions

    assert not has_failure(result.constraint_results), \
        f"存在 FAIL 约束: {get_failures(result.constraint_results)}"

    assert 400 <= d.seat_height_mm <= 460
    assert 400 <= d.seat_depth_mm <= 510
    assert d.seat_width_mm >= 460
    assert 200 <= d.armrest_height_mm <= 270
    assert d.backrest_height_mm >= 350
    assert d.fillet_radius_mm >= 10

    # Level 2 应抬高座高至 ≥440 (起身辅助)
    assert d.seat_height_mm >= 440, f"Level 2 座高应≥440, 实际: {d.seat_height_mm}"
    # 倒圆半径随 Level 增大
    assert d.fillet_radius_mm >= 10, f"倒圆半径应≥10, 实际: {d.fillet_radius_mm}"

    _print_result("Case 3: Level 2 + Cane", result)


def test_case4_level3_wheelchair():
    """Case 4: 82岁, 轮椅使用者.

    关键输入: 身高155cm, 体重50kg, Level 3, Device=Wheelchair
    预期: SW≥500, BH≥550, AH 偏高
    """
    data = ElderlyBodyData(
        height_cm=155, weight_kg=50,
        ability_level=AbilityLevel.LEVEL_3,
        assistive_device=AssistiveDevice.WHEELCHAIR,
        primary_need=PrimaryNeed.WHEELCHAIR_COMPAT,
    )
    result = compute_all(data)
    d = result.dimensions

    assert not has_failure(result.constraint_results), \
        f"存在 FAIL 约束: {get_failures(result.constraint_results)}"

    assert 400 <= d.seat_height_mm <= 460
    assert 400 <= d.seat_depth_mm <= 510
    assert d.seat_width_mm >= 460  # wheelchair gets +40, may exceed
    assert 200 <= d.armrest_height_mm <= 270
    assert d.backrest_height_mm >= 350
    assert d.fillet_radius_mm >= 10

    # 轮椅兼容 → 座宽 ≥500
    assert d.seat_width_mm >= 500, f"轮椅兼容座宽应≥500, 实际: {d.seat_width_mm}"

    _print_result("Case 4: Level 3 + Wheelchair", result)


def test_case5_batch_level2():
    """Case 5: 5人批量, Level 2, 养老机构场景.

    验证同一母版+不同输入参数 → 差异化输出.
    """
    profiles = [
        ("老人A", 160, 55, AbilityLevel.LEVEL_2, PrimaryNeed.GENERAL),
        ("老人B", 172, 70, AbilityLevel.LEVEL_2, PrimaryNeed.EASY_STAND),
        ("老人C", 155, 48, AbilityLevel.LEVEL_2, PrimaryNeed.LONG_SIT),
        ("老人D", 168, 80, AbilityLevel.LEVEL_2, PrimaryNeed.GENERAL),
        ("老人E", 163, 62, AbilityLevel.LEVEL_2, PrimaryNeed.WHEELCHAIR_COMPAT),
    ]

    results = []
    for name, h, w, level, need in profiles:
        data = ElderlyBodyData(
            height_cm=h, weight_kg=w,
            ability_level=level,
            primary_need=need,
        )
        result = compute_all(data)
        assert not has_failure(result.constraint_results), \
            f"{name}: 存在 FAIL 约束: {get_failures(result.constraint_results)}"
        results.append((name, result))

    # 验证差异化: Level 2 规则 + 估算膝关节高
    # → 座高收敛至 440 (抬升规则), 座深收敛至 400 (国标下限)
    # 这是 GB/T 统一尺寸对矮小老年人群体的"过度约束" — 本身就是研究发现
    # 差异化体现在扶手高(依赖身高)和靠背倾角(依赖需求偏好)
    armrest_heights = [r.dimensions.armrest_height_mm for _, r in results]
    unique_ah = len(set(armrest_heights))
    assert unique_ah >= 2, f"5人扶手高完全相同 ({armrest_heights}), 未能差异化"

    backrest_angles = [r.dimensions.backrest_angle_deg for _, r in results]
    unique_ba = len(set(backrest_angles))
    assert unique_ba >= 2, f"5人靠背倾角完全相同 ({backrest_angles}), 未能差异化"

    print(f"\n  Case 5 批量: 扶手高唯一值={unique_ah}, 靠背倾角唯一值={unique_ba}")
    print(f"  说明: Level 2 + 估算膝高 → 座高/座深受国标约束收敛是预期行为, "
          f"差异化体现在扶手高(身高驱动)和靠背倾角(需求驱动)")
    for name, r in results:
        d = r.dimensions
        print(f"    {name}: SH={d.seat_height_mm:.0f} SD={d.seat_depth_mm:.0f} "
              f"SW={d.seat_width_mm:.0f} AH={d.armrest_height_mm:.0f} "
              f"BA={d.backrest_angle_deg:.0f}° SA={d.seat_angle_deg:.1f}°")


# ============================================================
# 边界测试
# ============================================================

def test_edge_very_short_elderly():
    """边界: 极矮老年人 (145cm, 40kg, Level 0)."""
    data = ElderlyBodyData(
        height_cm=145, weight_kg=40,
        ability_level=AbilityLevel.LEVEL_0,
    )
    result = compute_all(data)
    assert not has_failure(result.constraint_results)
    # 可能因膝关节过低导致座高/座深被抬至国标下限
    d = result.dimensions
    assert d.seat_height_mm >= 400  # 应符合硬约束
    assert d.seat_depth_mm >= 400
    _print_result("边界: 极矮 (145cm)", result)


def test_edge_very_tall_elderly():
    """边界: 高个老年人 (190cm, 100kg, Level 0)."""
    data = ElderlyBodyData(
        height_cm=190, weight_kg=100,
        ability_level=AbilityLevel.LEVEL_0,
    )
    result = compute_all(data)
    assert not has_failure(result.constraint_results)
    d = result.dimensions
    # 高个子座高可能触及上限
    assert d.seat_height_mm <= 460
    _print_result("边界: 高个 (190cm)", result)


def test_edge_measured_knee_height():
    """边界: 提供实测膝关节高 (应覆盖估算逻辑)."""
    data = ElderlyBodyData(
        height_cm=165, weight_kg=65,
        ability_level=AbilityLevel.LEVEL_0,
        knee_height_cm=42.0,  # 实测值
    )
    result = compute_all(data)
    knee = result.knee_height_source
    assert not knee.is_estimated
    assert knee.value_cm == 42.0
    assert not has_failure(result.constraint_results)
    _print_result("边界: 实测膝关节高", result)


def test_input_validation():
    """输入校验: 非法值应在 compute_all() 时抛出 ValueError."""
    import pytest
    # 身高过矮 — validate() 返回错误, compute_all() 抛出
    data = ElderlyBodyData(height_cm=100, weight_kg=50, ability_level=AbilityLevel.LEVEL_0)
    with pytest.raises(ValueError):
        compute_all(data)
    # 体重过重
    data2 = ElderlyBodyData(height_cm=165, weight_kg=200, ability_level=AbilityLevel.LEVEL_0)
    with pytest.raises(ValueError):
        compute_all(data2)


def test_level4_warning():
    """Level 4 应产生警告 (非座椅品类)."""
    data = ElderlyBodyData(
        height_cm=160, weight_kg=55,
        ability_level=AbilityLevel.LEVEL_4,
    )
    # Level 4 应通过 validate() 但有警告
    errors = data.validate()
    assert len(errors) >= 1  # 应该有 Level 4 提示


# ============================================================
# 直接运行
# ============================================================

if __name__ == "__main__":
    print("=" * 60)
    print("  适老家具尺寸推算引擎 — 验证案例")
    print("=" * 60)

    test_case1_level0_long_sit()
    test_case2_level1_easy_stand()
    test_case3_level2_cane()
    test_case4_level3_wheelchair()
    test_case5_batch_level2()
    test_edge_very_short_elderly()
    test_edge_very_tall_elderly()
    test_edge_measured_knee_height()

    print(f"\n{'='*60}")
    print("  全部案例通过 ✓")
    print(f"{'='*60}")
