"""Suy luận Mamdani thuần Python cho ba nhóm biểu hiện stress.

Mô hình phục vụ đồ án, chưa được kiểm định lâm sàng. Không dùng ngưỡng DASS.
AND: min; implication: min; aggregation: max; defuzzification: centroid.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from itertools import product
from math import isfinite

from questionnaire import SYMPTOM_GROUPS


INPUT_LEVELS = ("Thấp", "Vừa", "Cao")
OUTPUT_LEVELS = ("Bình thường", "Nhẹ", "Vừa", "Nặng", "Rất nặng")
OUTPUT_CENTERS = (0.0, 25.0, 50.0, 75.0, 100.0)
OUTPUT_UNIVERSE = tuple(index / 10 for index in range(1001))


@dataclass(frozen=True)
class FuzzyRule:
    number: int
    antecedents: tuple[str, str, str]
    consequent: str


# Thứ tự đầu vào: khó thư giãn, dễ kích động, căng thẳng kéo dài.
# Chỉ số Thấp/Vừa/Cao = 0/1/2. Tổng 0..6 ánh xạ vào năm mức đầu ra.
# Đây là cách khai báo gọn đúng 27 luật đã đề xuất, không cộng điểm khảo sát.
_CONSEQUENT_BY_SUM = (0, 1, 2, 2, 3, 3, 4)
RULES = tuple(
    FuzzyRule(
        number=number,
        antecedents=tuple(INPUT_LEVELS[index] for index in indices),
        consequent=OUTPUT_LEVELS[_CONSEQUENT_BY_SUM[sum(indices)]],
    )
    for number, indices in enumerate(product(range(3), repeat=3), start=1)
)


@dataclass(frozen=True)
class ActivatedRule:
    rule: FuzzyRule
    memberships: tuple[float, float, float]
    strength: float


@dataclass(frozen=True)
class FuzzyResult:
    memberships: dict[str, dict[str, float]]
    activated_rules: tuple[ActivatedRule, ...]
    output_strengths: dict[str, float]
    universe: tuple[float, ...]
    aggregated_output: tuple[float, ...]
    score: float
    level: str
    conclusion_memberships: dict[str, float]


def fuzzify(value: float) -> dict[str, float]:
    """Ba hàm thuộc trên miền [0, 3], giữ nguyên độ chính xác đầu vào."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("Điểm trung bình phải là số hữu hạn trong khoảng 0–3.")
    if not isfinite(value) or not 0 <= value <= 3:
        raise ValueError("Điểm trung bình phải là số hữu hạn trong khoảng 0–3.")
    return {
        "Thấp": max(0.0, 1.0 - value / 1.5),
        "Vừa": max(0.0, 1.0 - abs(value - 1.5) / 1.5),
        "Cao": max(0.0, (value - 1.5) / 1.5),
    }


def output_memberships(score: float) -> dict[str, float]:
    """Tam giác rộng 50, tâm cách nhau 25; hai đầu là hàm vai trên [0, 100]."""
    if not isfinite(score) or not 0 <= score <= 100:
        raise ValueError("Chỉ số đầu ra phải nằm trong khoảng 0–100.")
    return {
        label: max(0.0, 1.0 - abs(score - center) / 25.0)
        for label, center in zip(OUTPUT_LEVELS, OUTPUT_CENTERS)
    }


def classify_score(score: float) -> str:
    """Chọn độ thuộc đầu ra lớn nhất tại điểm trọng tâm; hòa thì chọn mức cao hơn."""
    degrees = output_memberships(score)
    return max(
        OUTPUT_LEVELS,
        key=lambda label: (round(degrees[label], 12), OUTPUT_LEVELS.index(label)),
    )


_OUTPUT_CURVES = tuple(output_memberships(value) for value in OUTPUT_UNIVERSE)


def centroid(universe: tuple[float, ...], membership: tuple[float, ...]) -> float:
    """Tích phân diện tích và mômen của đường tuyến tính từng đoạn.

    Đường tổng hợp được lấy mẫu với bước 0,1 trên [0, 100]. Không dùng
    trung bình trọng số các đỉnh hoặc chọn luật mạnh nhất thay cho centroid.
    """
    area = moment = 0.0
    for left, right, height_left, height_right in zip(
        universe, universe[1:], membership, membership[1:]
    ):
        width = right - left
        area += width * (height_left + height_right) / 2.0
        moment += width / 6.0 * (
            (2 * left + right) * height_left + (left + 2 * right) * height_right
        )
    if area <= 0:
        raise ValueError("Không có vùng đầu ra để giải mờ.")
    return moment / area


def infer_stress(averages: Mapping[str, float]) -> FuzzyResult:
    """Mờ hóa → kích hoạt toàn bộ luật → cắt/ghép đầu ra → trọng tâm → nhãn."""
    if set(averages) != {group.key for group in SYMPTOM_GROUPS}:
        raise ValueError("Cần điểm trung bình của đúng ba nhóm biểu hiện.")
    memberships = {group.key: fuzzify(averages[group.key]) for group in SYMPTOM_GROUPS}
    strengths = dict.fromkeys(OUTPUT_LEVELS, 0.0)
    activated = []
    for rule in RULES:
        degrees = tuple(
            memberships[group.key][term]
            for group, term in zip(SYMPTOM_GROUPS, rule.antecedents)
        )
        strength = min(degrees)
        if strength > 0:
            activated.append(ActivatedRule(rule, degrees, strength))
            strengths[rule.consequent] = max(strengths[rule.consequent], strength)

    aggregated = tuple(
        max(min(strengths[label], curve[label]) for label in OUTPUT_LEVELS)
        for curve in _OUTPUT_CURVES
    )
    score = centroid(OUTPUT_UNIVERSE, aggregated)
    conclusion_memberships = output_memberships(score)
    # Làm tròn chỉ để so sánh hòa trong sai số số thực, không làm tròn score.
    # Nếu hai mức bằng nhau tại trung điểm, chọn mức cao hơn.
    level = classify_score(score)
    return FuzzyResult(
        memberships=memberships,
        activated_rules=tuple(sorted(activated, key=lambda item: (-item.strength, item.rule.number))),
        output_strengths=strengths,
        universe=OUTPUT_UNIVERSE,
        aggregated_output=aggregated,
        score=score,
        level=level,
        conclusion_memberships=conclusion_memberships,
    )
