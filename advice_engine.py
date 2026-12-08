"""Suy diễn tiến chọn lời khuyên từ các mức trội, giữ mọi trường hợp hòa.

Không nhân trọng số, lọc theo ngưỡng độ thuộc hoặc giải mờ thêm. Kết quả
rỗng của luật Thấp không có nghĩa người dùng không cần hỗ trợ.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from math import isfinite

from advice_kb import ADVICE_ITEMS, ADVICE_RULES, Advice, AdviceRule
from fuzzy_engine import INPUT_LEVELS
from questionnaire import SYMPTOM_GROUPS


TIE_TOLERANCE = 1e-9


@dataclass(frozen=True)
class AppliedAdviceRule:
    rule: AdviceRule
    degree: float


@dataclass(frozen=True)
class AdviceSelection:
    advice: Advice
    applied_rules: tuple[AppliedAdviceRule, ...]


@dataclass(frozen=True)
class GroupAdviceResult:
    group_key: str
    group_title: str
    memberships: dict[str, float]
    maximum_degree: float
    dominant_levels: tuple[str, ...]
    applied_rules: tuple[AppliedAdviceRule, ...]
    selections: tuple[AdviceSelection, ...]


def _validate_memberships(memberships: Mapping[str, Mapping[str, float]]) -> None:
    if not isinstance(memberships, Mapping) or set(memberships) != {group.key for group in SYMPTOM_GROUPS}:
        raise ValueError("Cần độ thuộc của đúng ba nhóm biểu hiện để chọn lời khuyên.")
    for group in SYMPTOM_GROUPS:
        degrees = memberships[group.key]
        if not isinstance(degrees, Mapping) or set(degrees) != set(INPUT_LEVELS):
            raise ValueError(f"Nhóm '{group.title}' cần đủ độ thuộc Thấp, Vừa và Cao.")
        if any(
            isinstance(value, bool) or not isinstance(value, (int, float))
            or not isfinite(value) or not 0 <= value <= 1
            for value in degrees.values()
        ):
            raise ValueError(f"Độ thuộc của nhóm '{group.title}' phải là số hữu hạn trong khoảng 0–1.")
        if max(degrees.values()) <= 0:
            raise ValueError(f"Nhóm '{group.title}' phải có ít nhất một độ thuộc lớn hơn 0.")


def _validate_rules(rules: Sequence[AdviceRule], advice_by_id: Mapping[str, Advice]) -> None:
    """Lỗi kho luật phải được báo, không giả thành kết quả rỗng của người dùng."""
    group_keys = {group.key for group in SYMPTOM_GROUPS}
    if len({rule.id for rule in rules}) != len(rules):
        raise ValueError("Mã luật lời khuyên bị trùng.")
    for rule in rules:
        if rule.group_key not in group_keys or rule.level not in INPUT_LEVELS:
            raise ValueError(f"Luật '{rule.id}' có điều kiện không hợp lệ.")
        for advice_id in rule.advice_ids:
            if advice_id not in advice_by_id or advice_by_id[advice_id].group_key != rule.group_key:
                raise ValueError(f"Luật '{rule.id}' tham chiếu lời khuyên không hợp lệ.")
    if {(rule.group_key, rule.level) for rule in rules} != {
        (group.key, level) for group in SYMPTOM_GROUPS for level in INPUT_LEVELS
    }:
        raise ValueError("Kho luật cần bao phủ đủ ba mức của từng nhóm biểu hiện.")


def infer_advice(
    memberships: Mapping[str, Mapping[str, float]],
    *,
    rules: Sequence[AdviceRule] = ADVICE_RULES,
) -> tuple[GroupAdviceResult, ...]:
    """Trả kết quả ba nhóm theo thứ tự bảng hỏi, từ độ thuộc chưa làm tròn.

    Các mức cách giá trị lớn nhất không quá 1e-9 đều được giữ. Không yêu cầu
    tổng độ thuộc bằng 1 vì đó không phải điều kiện chung của tập mờ.
    """
    _validate_memberships(memberships)
    advice_by_id = {advice.id: advice for advice in ADVICE_ITEMS}
    _validate_rules(rules, advice_by_id)
    results = []
    for group in SYMPTOM_GROUPS:
        degrees = {level: float(memberships[group.key][level]) for level in INPUT_LEVELS}
        maximum = max(degrees.values())
        dominant = tuple(level for level in INPUT_LEVELS if maximum - degrees[level] <= TIE_TOLERANCE)
        applied = tuple(
            AppliedAdviceRule(rule, degrees[rule.level])
            for rule in sorted(rules, key=lambda rule: (INPUT_LEVELS.index(rule.level), rule.id))
            if rule.group_key == group.key and rule.level in dominant
        )
        provenance: dict[str, list[AppliedAdviceRule]] = {}
        for match in applied:
            for advice_id in match.rule.advice_ids:
                provenance.setdefault(advice_id, []).append(match)
        selected_ids = sorted(provenance, key=lambda advice_id: (
            advice_by_id[advice_id].display_order, advice_id,
        ))
        selections = tuple(
            AdviceSelection(advice_by_id[advice_id], tuple(provenance[advice_id]))
            for advice_id in selected_ids
        )
        results.append(GroupAdviceResult(
            group_key=group.key,
            group_title=group.title,
            memberships=degrees,
            maximum_degree=maximum,
            dominant_levels=dominant,
            applied_rules=applied,
            selections=selections,
        ))
    return tuple(results)
