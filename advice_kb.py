"""Nội dung và luật chọn lời khuyên theo nhóm biểu hiện.

Nội dung biên soạn từ nguồn tham khảo; việc gán vào mức Vừa/Cao là thiết kế
của đồ án, chưa được kiểm định lâm sàng. Thứ tự hiển thị không phải trọng số.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class AdviceSource:
    title: str
    url: str


@dataclass(frozen=True)
class Advice:
    id: str
    group_key: str
    title: str
    content: str
    display_order: int
    sources: tuple[AdviceSource, ...]


@dataclass(frozen=True)
class AdviceRule:
    id: str
    group_key: str
    level: str
    advice_ids: tuple[str, ...]


NHS_STRESS = AdviceSource(
    "NHS — Stress",
    "https://www.nhs.uk/mental-health/feelings-symptoms-behaviours/feelings-and-symptoms/stress/",
)
NHS_ANGER = AdviceSource(
    "NHS — Anger",
    "https://www.nhs.uk/mental-health/feelings-symptoms-behaviours/feelings-and-symptoms/anger/",
)
WHO_STRESS_GUIDE = AdviceSource(
    "WHO — Doing What Matters in Times of Stress",
    "https://www.who.int/publications/i/item/9789240003927",
)


ADVICE_ITEMS: tuple[Advice, ...] = (
    Advice(
        "TG01", "difficulty_relaxing", "Dành khoảng nghỉ",
        "Tạm dừng công việc, dành một khoảng nghỉ và chuyển sang hoạt động nhẹ phù hợp.",
        1, (NHS_STRESS,),
    ),
    Advice(
        "TG02", "difficulty_relaxing", "Hoạt động yêu thích",
        "Chọn một hoạt động yêu thích để nghỉ ngơi, thay vì tiếp tục mang công việc vào khoảng nghỉ.",
        2, (NHS_STRESS,),
    ),
    Advice(
        "TG03", "difficulty_relaxing", "Hướng chú ý về hiện tại",
        "Cảm nhận bàn chân chạm đất, chú ý những gì đang nhìn, nghe và chạm thấy.",
        3, (WHO_STRESS_GUIDE,),
    ),
    Advice(
        "TG04", "difficulty_relaxing", "Nhận diện suy nghĩ",
        "Nhận diện suy nghĩ đang gây áp lực, gọi tên nó và nhẹ nhàng quay lại hoạt động đang làm.",
        4, (WHO_STRESS_GUIDE,),
    ),
    Advice(
        "KD01", "irritability", "Nhận diện dấu hiệu",
        "Chú ý những dấu hiệu bắt đầu bực bội để nhận ra cảm xúc sớm.",
        1, (NHS_ANGER,),
    ),
    Advice(
        "KD02", "irritability", "Nhận diện tình huống",
        "Nhận diện tình huống thường khiến mình bực bội và chuẩn bị cách phản hồi bình tĩnh hơn.",
        2, (NHS_ANGER,),
    ),
    Advice(
        "KD03", "irritability", "Tạm dừng phản hồi",
        "Dành thời gian suy nghĩ trước khi phản hồi; có thể đếm chậm đến 10 và thở nhẹ nhàng.",
        3, (NHS_ANGER,),
    ),
    Advice(
        "KD04", "irritability", "Trao đổi với người tin cậy",
        "Chia sẻ điều khiến mình bực bội với một người tin cậy, không trực tiếp liên quan đến tình huống.",
        4, (NHS_ANGER,),
    ),
    Advice(
        "CT01", "persistent_tension", "Xác định ưu tiên",
        "Liệt kê các việc đang gây áp lực và chọn một việc quan trọng để xử lý trước.",
        1, (NHS_STRESS,),
    ),
    Advice(
        "CT02", "persistent_tension", "Tập trung việc có thể thay đổi",
        "Phân biệt việc có thể tác động với việc ngoài tầm kiểm soát; chọn một hành động có thể thực hiện.",
        2, (NHS_STRESS,),
    ),
    Advice(
        "CT03", "persistent_tension", "Chia nhỏ nhiệm vụ",
        "Chia nhiệm vụ gây áp lực thành các bước nhỏ và đặt mục tiêu có thể thực hiện.",
        3, (NHS_STRESS,),
    ),
    Advice(
        "CT04", "persistent_tension", "Tìm sự hỗ trợ",
        "Chia sẻ áp lực với người tin cậy và trao đổi về sự hỗ trợ cụ thể mình đang cần.",
        4, (NHS_STRESS,),
    ),
)


ADVICE_RULES: tuple[AdviceRule, ...] = (
    AdviceRule("R_TG_LOW", "difficulty_relaxing", "Thấp", ()),
    AdviceRule("R_TG_MED", "difficulty_relaxing", "Vừa", ("TG01", "TG02")),
    AdviceRule("R_TG_HIGH", "difficulty_relaxing", "Cao", ("TG01", "TG03", "TG04")),
    AdviceRule("R_KD_LOW", "irritability", "Thấp", ()),
    AdviceRule("R_KD_MED", "irritability", "Vừa", ("KD01", "KD02")),
    AdviceRule("R_KD_HIGH", "irritability", "Cao", ("KD01", "KD03", "KD04")),
    AdviceRule("R_CT_LOW", "persistent_tension", "Thấp", ()),
    AdviceRule("R_CT_MED", "persistent_tension", "Vừa", ("CT01", "CT02")),
    AdviceRule("R_CT_HIGH", "persistent_tension", "Cao", ("CT01", "CT03", "CT04")),
)
