"""GB/T 44437-2024 能力等级、辅具类型、核心诉求枚举定义."""

from enum import Enum


class AbilityLevel(Enum):
    """GB/T 44437-2024 §5.1 老年人能力等级."""

    LEVEL_0 = 0  # 能力完好
    LEVEL_1 = 1  # 轻度失能
    LEVEL_2 = 2  # 中度失能
    LEVEL_3 = 3  # 重度失能
    LEVEL_4 = 4  # 完全失能（照护型，非座椅品类）

    @property
    def label(self):
        labels = {
            0: "能力完好",
            1: "轻度失能",
            2: "中度失能",
            3: "重度失能",
            4: "完全失能",
        }
        return labels[self.value]


class AssistiveDevice(Enum):
    """辅具类型."""

    NONE = "none"
    CANE = "cane"
    WALKER = "walker"
    WHEELCHAIR = "wheelchair"

    @property
    def label(self):
        labels = {
            "none": "无辅具",
            "cane": "手杖",
            "walker": "助行器",
            "wheelchair": "轮椅",
        }
        return labels[self.value]


class PrimaryNeed(Enum):
    """核心诉求."""

    EASY_STAND = "方便起身"
    LONG_SIT = "长时间坐"
    WHEELCHAIR_COMPAT = "轮椅兼容"
    GENERAL = "通用"

    @property
    def label(self):
        return self.value
