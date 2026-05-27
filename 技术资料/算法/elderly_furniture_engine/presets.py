"""Level 0-4 预设参数配置.

用于快速启动、用户未提供详细数据时的降级方案,
以及批量场景的默认参数组.

数据来源: GB/T 44437-2024 + A06 MDPI 2025 实验证据
"""

from .enums import AbilityLevel

# Level 0-3 预设 (Level 4 为照护型, 非标准座椅品类)
LEVEL_PRESETS = {
    0: {
        "description": "能力完好 — 基础适老尺寸, 侧重通用性",
        "typical_age": "60-70",
        "seat_height_mm": 450,
        "seat_depth_mm": 420,
        "seat_width_mm": 460,
        "armrest_height_mm": 220,
        "backrest_height_mm": 380,
        "backrest_angle_deg": 100,
        "seat_angle_deg": 2.0,
        "fillet_radius_mm": 10,
        "load_factor": 1.14,
    },
    1: {
        "description": "轻度失能 — 增加扶手支撑面, 稍微后倾",
        "typical_age": "70-78",
        "seat_height_mm": 450,
        "seat_depth_mm": 410,
        "seat_width_mm": 480,
        "armrest_height_mm": 230,
        "backrest_height_mm": 430,
        "backrest_angle_deg": 103,
        "seat_angle_deg": 2.5,
        "fillet_radius_mm": 10,
        "load_factor": 1.117,
    },
    2: {
        "description": "中度失能 — 扶手延伸至前缘, 助力弹簧, 较高座面",
        "typical_age": "75-82",
        "seat_height_mm": 460,
        "seat_depth_mm": 400,
        "seat_width_mm": 500,
        "armrest_height_mm": 240,
        "backrest_height_mm": 480,
        "backrest_angle_deg": 105,
        "seat_angle_deg": 3.0,
        "fillet_radius_mm": 15,
        "load_factor": 1.083,
    },
    3: {
        "description": "重度失能 — 高靠背, 电动升降, 倾角可调, 侧翼扶手",
        "typical_age": "80-90",
        "seat_height_mm": 460,
        "seat_depth_mm": 400,
        "seat_width_mm": 500,
        "armrest_height_mm": 250,
        "backrest_height_mm": 550,
        "backrest_angle_deg": 107,
        "seat_angle_deg": 3.5,
        "fillet_radius_mm": 15,
        "load_factor": 1.026,
    },
}


def get_preset(level: AbilityLevel) -> dict:
    """获取指定能力等级的预设参数.

    Args:
        level: 能力等级 (0-3).

    Returns:
        预设参数字典. Level 4 返回空字典并附提示.
    """
    if level == AbilityLevel.LEVEL_4:
        return {
            "description": "完全失能 — 适用照护型移位椅/护理床, 非标准座椅品类",
            "note": "Level 4 不适用于座椅预设, 请参考 GB/T 44437 床类参数",
        }
    return LEVEL_PRESETS.get(level.value, LEVEL_PRESETS[0]).copy()
