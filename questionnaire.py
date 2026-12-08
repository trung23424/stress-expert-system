"""Bảng hỏi stress của đồ án và các giá trị đầu vào cho suy luận mờ."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass


SCORE_LABELS: dict[int, str] = {
    0: "0: Không đúng",
    1: "1: Đúng một phần",
    2: "2: Đúng phần lớn",
    3: "3: Hoàn toàn đúng",
}


@dataclass(frozen=True)
class SymptomGroup:
    key: str
    title: str
    description: str
    questions: tuple[str, ...]


SYMPTOM_GROUPS: tuple[SymptomGroup, ...] = (
    SymptomGroup(
        key="difficulty_relaxing",
        title="Khó thư giãn",
        description="Khả năng thả lỏng và nghỉ ngơi sau các hoạt động hằng ngày.",
        questions=(
            "Tôi thấy khó thả lỏng cơ thể khi ngồi nghỉ.",
            "Tôi khó ngừng nghĩ về công việc hoặc việc học khi đã đến lúc nghỉ ngơi.",
            "Tôi khó cảm thấy thoải mái ngay cả khi đang làm điều mình yêu thích.",
        ),
    ),
    SymptomGroup(
        key="irritability",
        title="Dễ kích động",
        description="Mức độ dễ cáu gắt, mất kiên nhẫn và phản ứng mạnh.",
        questions=(
            "Tôi dễ cáu gắt vì những chuyện nhỏ trong sinh hoạt hằng ngày.",
            "Tôi dễ mất kiên nhẫn khi phải chờ đợi.",
            "Tôi phản ứng gay gắt hơn mình mong muốn khi có việc không như ý.",
        ),
    ),
    SymptomGroup(
        key="persistent_tension",
        title="Căng thẳng kéo dài",
        description="Sự kéo dài và lặp lại của cảm giác căng thẳng trong tuần.",
        questions=(
            "Tôi cảm thấy căng thẳng trong nhiều thời điểm của một ngày.",
            "Cảm giác căng thẳng của tôi kéo dài ngay cả sau khi việc gây áp lực đã kết thúc.",
            "Cảm giác căng thẳng lặp lại ở nhiều ngày trong tuần.",
        ),
    ),
)


def calculate_group_averages(
    answers: Mapping[str, Sequence[int | None]],
) -> dict[str, float]:
    """Trả về trung bình 0–3 từng nhóm; không coi câu bỏ trống là 0 điểm.

    Giữ nguyên độ chính xác để bước suy luận mờ sử dụng. Chỉ làm tròn khi
    hiển thị trên giao diện. Mỗi câu trong cùng nhóm có trọng số bằng nhau.
    """
    expected_keys = {group.key for group in SYMPTOM_GROUPS}
    if set(answers) != expected_keys:
        raise ValueError("Cần cung cấp câu trả lời cho đúng ba nhóm biểu hiện.")

    averages: dict[str, float] = {}
    for group in SYMPTOM_GROUPS:
        values = answers[group.key]
        if len(values) != len(group.questions):
            raise ValueError(f"Nhóm '{group.title}' cần đủ {len(group.questions)} câu trả lời.")
        if any(type(value) is not int or value not in SCORE_LABELS for value in values):
            raise ValueError(f"Vui lòng trả lời đủ các câu trong nhóm '{group.title}' bằng điểm 0–3.")
        averages[group.key] = sum(values) / len(values)
    return averages
