"""
Hệ chuyên gia đánh giá mức độ căng thẳng (DASS-21) - Tầng Giao diện & Tích hợp.
Kiến trúc 2 tầng:
  - Tầng Tri thức (Backend): SWI-Prolog (stress_kb.pl)
  - Tầng Giao diện & Tích hợp (Frontend): Python + Streamlit + PySwip
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import streamlit as st

# ==============================================================================
# CẤU HÌNH & HẰNG SỐ
# ==============================================================================

BASE_DIR = Path(__file__).resolve().parent
KB_FILE_PATH = BASE_DIR / "stress_kb.pl"

SCORE_LABELS: dict[int, str] = {
    0: "0: Không đúng",
    1: "1: Đúng một phần",
    2: "2: Đúng phần lớn",
    3: "3: Hoàn toàn đúng",
}

SYMPTOM_OPTIONS: list[str] = [
    "Mất ngủ",
    "Căng cơ",
    "Đau đầu",
    "Mệt mỏi kéo dài",
    "Hồi hộp / Lo âu",
]

DASS21_QUESTIONS: list[str] = [
    "1. Tôi thấy khó mà thoải mái được.",
    "2. Tôi bị khô miệng.",
    "3. Tôi dường như chẳng có chút cảm xúc tích cực nào.",
    "4. Tôi bị rối loạn nhịp thở (thở gấp, khó thở dù chẳng làm việc gì nặng).",
    "5. Tôi thấy khó bắt tay vào công việc.",
    "6. Tôi có xu hướng phản ứng thái quá với mọi tình huống.",
    "7. Tôi bị run (ví dụ: run tay).",
    "8. Tôi thấy mình đang tiêu tốn quá nhiều năng lượng thần kinh.",
    "9. Tôi lo lắng về những tình huống có thể khiến tôi hoảng sợ hoặc biến mình thành trò cười.",
    "10. Tôi thấy mình chẳng có gì để mong đợi cả.",
    "11. Tôi thấy bản thân dễ bị kích động.",
    "12. Tôi thấy khó thư giãn được.",
    "13. Tôi cảm thấy chán nản, buồn bã.",
    "14. Tôi không chấp nhận được việc có cái gì đó xen vào cản trở công việc đang làm.",
    "15. Tôi thấy mình gần như hoảng loạn.",
    "16. Tôi không thấy hăng hái với bất kỳ việc gì nữa.",
    "17. Tôi cảm thấy mình chẳng đáng làm người.",
    "18. Tôi thấy mình khá dễ phật ý, tự ái.",
    "19. Tôi nghe thấy rõ tiếng nhịp tim dù chẳng làm việc gì cả (ví dụ: nhịp tim tăng, tim đập lỡ nhịp).",
    "20. Tôi hay sợ vô cớ.",
    "21. Tôi thấy cuộc sống vô nghĩa.",
]


@dataclass
class InferenceResult:
    """Kết quả suy luận từ Hệ chuyên gia (Prolog hoặc Mock Mode)."""

    total_score: int
    level: str
    symptom: str
    recommendations: list[str]
    explanation: str
    engine_mode: str  # "prolog" hoặc "mock"
    fallback_reason: str | None = None


# ==============================================================================
# CẦU NỐI PYTHON - PROLOG (DATA CONTRACT)
# ==============================================================================


def normalize_prolog_value(value: Any) -> str:
    """Chuẩn hóa giá trị trả về từ pyswip (bytes, Atom, str, số...) sang str UTF-8."""
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace").strip()
    if isinstance(value, str):
        return value.strip()
    # Một số đối tượng của pyswip (như Atom) có thuộc tính .value hoặc chuyển qua str()
    if hasattr(value, "value"):
        raw = value.value
        if isinstance(raw, bytes):
            return raw.decode("utf-8", errors="replace").strip()
        return str(raw).strip()
    return str(value).strip()


def escape_prolog_atom(text: str) -> str:
    """Escape dấu nháy đơn để truyền chuỗi an toàn vào câu truy vấn Prolog."""
    return text.replace("\\", "\\\\").replace("'", "\\'")


@st.cache_resource
def _load_prolog_resource(kb_path_posix: str) -> tuple[Any | None, str | None]:
    """
    Khởi tạo SWI-Prolog và nạp file tri thức stress_kb.pl.
    Sử dụng @st.cache_resource để tránh xung đột luồng và nạp lại file nhiều lần.
    """
    try:
        from pyswip import Prolog  # pylint: disable=import-outside-toplevel
    except Exception as exc:  # noqa: BLE001
        return None, f"Không thể nạp thư viện pyswip ({exc})."

    try:
        prolog = Prolog()
        prolog.consult(kb_path_posix)
        return prolog, None
    except Exception as exc:  # noqa: BLE001
        return None, f"Không thể kết nối SWI-Prolog hoặc nạp `stress_kb.pl` ({exc})."


def init_prolog_engine(kb_path: Path) -> tuple[Any | None, str | None]:
    """
    Kiểm tra sự tồn tại của file tri thức trước khi gọi hàm cache khởi tạo Prolog.

    Returns:
        (prolog_instance, error_message):
        - Thành công: (Prolog(), None)
        - Thất bại: (None, lý do lỗi)
    """
    if not kb_path.exists():
        return None, f"Không tìm thấy file tri thức `{kb_path.name}`."
    # Dùng POSIX path (dấu '/') để tránh lỗi escape ký tự '\' trên Windows khi consult
    return _load_prolog_resource(kb_path.as_posix())


def query_prolog_expert_system(
    prolog: Any,
    score: int,
    symptom: str,
) -> tuple[str, list[str], str]:
    """
    Truy vấn 3 predicates đã thống nhất với nhóm Prolog:
      1. stress_level(Score, Level).
      2. recommendation(Level, Symptom, Rec). -> Fallback: recommendation(Level, _, Rec).
      3. explain(Score, Level, Reason).
    """
    # 1. Truy vấn mức độ căng thẳng
    level_solutions = list(prolog.query(f"stress_level({score}, Level)"))
    if not level_solutions:
        raise ValueError(f"Prolog không trả về kết quả cho stress_level({score}, Level).")
    level = normalize_prolog_value(level_solutions[0].get("Level"))

    escaped_level = escape_prolog_atom(level)
    escaped_symptom = escape_prolog_atom(symptom)

    # 2. Truy vấn phương pháp thư giãn theo Level & Symptom (có fallback)
    rec_solutions = list(
        prolog.query(f"recommendation('{escaped_level}', '{escaped_symptom}', Rec)")
    )
    if not rec_solutions:
        rec_solutions = list(
            prolog.query(f"recommendation('{escaped_level}', _, Rec)")
        )

    recommendations: list[str] = []
    seen: set[str] = set()
    for item in rec_solutions:
        rec_text = normalize_prolog_value(item.get("Rec"))
        if rec_text and rec_text not in seen:
            seen.add(rec_text)
            recommendations.append(rec_text)

    # 3. Truy vấn bộ giải thích
    explain_solutions = list(
        prolog.query(f"explain({score}, '{escaped_level}', Reason)")
    )
    if explain_solutions:
        explanation = normalize_prolog_value(explain_solutions[0].get("Reason"))
    else:
        explanation = (
            f"Hệ thống xác định mức độ '{level}' dựa trên tổng điểm {score}/63 "
            "từ tập luật trong cơ sở tri thức."
        )

    return level, recommendations, explanation


# ==============================================================================
# CHẾ ĐỘ GIẢ LẬP (MOCK MODE)
# ==============================================================================


def mock_stress_level(score: int) -> tuple[str, str]:
    """Quy đổi tổng điểm (0 - 63) sang mức độ căng thẳng và khoảng điểm tương ứng."""
    if score <= 14:
        return "Bình thường", "0 - 14"
    if score <= 18:
        return "Nhẹ", "15 - 18"
    if score <= 25:
        return "Vừa", "19 - 25"
    if score <= 33:
        return "Nặng", "26 - 33"
    return "Rất nặng", "34 - 63"


def mock_recommendations(level: str, symptom: str) -> list[str]:
    """Sinh danh sách giải pháp đề xuất dựa trên mức độ căng thẳng và triệu chứng."""
    base_by_level: dict[str, list[str]] = {
        "Bình thường": [
            "Duy trì thói quen sinh hoạt điều độ, ngủ đủ 7-8 giờ mỗi ngày.",
            "Tập thể dục nhẹ nhàng 20-30 phút/ngày (đi bộ, đạp xe, giãn cơ).",
            "Dành thời gian cho sở thích cá nhân và kết nối với bạn bè, gia đình.",
        ],
        "Nhẹ": [
            "Thực hành bài tập hít thở sâu 4-7-8 trong 5-10 phút mỗi ngày.",
            "Sắp xếp lại thời gian biểu, chia nhỏ công việc và nghỉ giải lao theo chu kỳ 25-5 (Pomodoro).",
            "Hạn chế caffeine (cà phê, trà đặc) vào buổi chiều và tối.",
        ],
        "Vừa": [
            "Thực hành thiền chánh niệm (Mindfulness) hoặc yoga 15-20 phút mỗi ngày.",
            "Viết nhật ký cảm xúc để nhận diện và giải tỏa nguyên nhân gây áp lực.",
            "Giảm tải khối lượng công việc tạm thời, chia sẻ áp lực với người tin cậy.",
        ],
        "Nặng": [
            "Tạm dừng các tác nhân gây căng thẳng không khẩn cấp để ưu tiên phục hồi tinh thần.",
            "Áp dụng kỹ thuật thư giãn cơ bắp tiến triển (PMR) trước khi ngủ.",
            "Chủ động trao đổi với chuyên viên tâm lý học đường hoặc bác sĩ chuyên khoa để được hỗ trợ.",
        ],
        "Rất nặng": [
            "Liên hệ sớm với bác sĩ tâm thần hoặc chuyên gia tâm lý lâm sàng để được thăm khám chuyên sâu.",
            "Thông báo tình trạng hiện tại cho người thân/gia đình để có sự đồng hành và hỗ trợ kịp thời.",
            "Tuyệt đối tránh tự ý sử dụng chất kích thích hoặc thuốc an thần khi chưa có chỉ định y khoa.",
        ],
    }

    by_symptom: dict[str, list[str]] = {
        "Mất ngủ": [
            "Thiết lập giờ ngủ cố định, tránh ánh sáng xanh (điện thoại, máy tính) ít nhất 45 phút trước khi ngủ.",
            "Ngâm chân nước ấm hoặc uống trà hoa cúc không caffeine vào buổi tối.",
        ],
        "Căng cơ": [
            "Thực hiện bài tập giãn cơ cổ - vai - gáy mỗi 2 giờ làm việc.",
            "Chườm ấm vùng cơ bị co cứng hoặc tắm nước ấm để tăng lưu thông máu.",
        ],
        "Đau đầu": [
            "Nghỉ mắt khỏi màn hình theo quy tắc 20-20-20 và đảm bảo ánh sáng phòng làm việc dịu nhẹ.",
            "Uống đủ nước, xoa bóp nhẹ vùng thái dương và giữ không gian yên tĩnh.",
        ],
        "Mệt mỏi kéo dài": [
            "Kiểm tra lại chế độ dinh dưỡng, bổ sung đủ nước, vitamin nhóm B và chất đạm.",
            "Chia nhỏ mục tiêu trong ngày thành các bước rất nhỏ để tránh kiệt sức.",
        ],
        "Hồi hộp / Lo âu": [
            "Áp dụng kỹ thuật tiếp đất 5-4-3-2-1 (nhận biết 5 thứ nhìn thấy, 4 thứ chạm được...) khi cơn lo âu xuất hiện.",
            "Hít vào chậm bằng mũi 4 giây, giữ 2 giây, thở ra bằng miệng 6 giây để điều hòa nhịp tim.",
        ],
    }

    recs = list(by_symptom.get(symptom, []))
    recs.extend(base_by_level.get(level, []))
    return recs


def mock_explain(score: int, level: str, score_range: str, symptom: str) -> str:
    """Sinh chuỗi giải thích vết suy luận trong Mock Mode."""
    return (
        f"[Vết suy luận giả lập]\n"
        f"1. Luật phân loại: Tổng điểm khảo sát DASS-21 đạt {score}/63 điểm, "
        f"nằm trong ngưỡng [{score_range}] -> Suy ra mức độ căng thẳng: '{level}'.\n"
        f"2. Luật khuyến nghị: Kết hợp mức độ '{level}' và triệu chứng chính đi kèm '{symptom}' "
        f"để truy xuất các phương pháp thư giãn và can thiệp phù hợp."
    )


def run_inference(score: int, symptom: str) -> InferenceResult:
    """
    Điều phối suy luận: ưu tiên SWI-Prolog qua pyswip,
    tự động chuyển sang Mock Mode nếu thiếu file .pl hoặc chưa cài SWI-Prolog.
    """
    prolog, init_error = init_prolog_engine(KB_FILE_PATH)

    if prolog is not None:
        try:
            level, recs, explanation = query_prolog_expert_system(prolog, score, symptom)
            return InferenceResult(
                total_score=score,
                level=level,
                symptom=symptom,
                recommendations=recs,
                explanation=explanation,
                engine_mode="prolog",
            )
        except Exception as exc:  # noqa: BLE001
            init_error = f"Lỗi truy vấn Prolog ({exc})"

    # Fallback sang Mock Mode
    level, score_range = mock_stress_level(score)
    recs = mock_recommendations(level, symptom)
    explanation = mock_explain(score, level, score_range, symptom)
    return InferenceResult(
        total_score=score,
        level=level,
        symptom=symptom,
        recommendations=recs,
        explanation=explanation,
        engine_mode="mock",
        fallback_reason=init_error,
    )


# ==============================================================================
# GIAO DIỆN STREAMLIT (UI / UX)
# ==============================================================================


def render_level_alert(level: str) -> None:
    """Hiển thị thẻ cảnh báo màu sắc tương ứng với mức độ căng thẳng."""
    normalized = level.strip().lower()
    if normalized == "bình thường":
        st.success(f"🟢 Mức độ căng thẳng: **{level}** — Trạng thái tâm lý ổn định.")
    elif normalized == "nhẹ":
        st.info(f"🔵 Mức độ căng thẳng: **{level}** — Có dấu hiệu căng thẳng nhẹ, nên điều chỉnh nhịp sinh hoạt.")
    elif normalized == "vừa":
        st.warning(f"🟠 Mức độ căng thẳng: **{level}** — Cần chủ động áp dụng các biện pháp thư giãn và giảm tải.")
    elif normalized == "nặng":
        st.error(f"🔴 Mức độ căng thẳng: **{level}** — Mức độ cao, khuyến nghị tìm sự hỗ trợ chuyên môn.")
    else:
        st.error(f"🚨 Mức độ căng thẳng: **{level}** — Cảnh báo nghiêm trọng, cần thăm khám chuyên gia sớm.")


def main() -> None:
    st.set_page_config(
        page_title="Hệ chuyên gia đánh giá căng thẳng (DASS-21)",
        page_icon="🧠",
        layout="centered",
    )

    st.title("🧠 Hệ chuyên gia đánh giá mức độ căng thẳng")
    st.markdown(
        "Công cụ hỗ trợ sàng lọc mức độ căng thẳng dựa trên thang đo chuẩn **DASS-21** "
        "(21 câu hỏi, thang điểm 0–63) kết hợp cơ sở tri thức luật suy diễn."
    )

    # Kiểm tra trạng thái kết nối tầng tri thức Prolog
    _, init_error = init_prolog_engine(KB_FILE_PATH)
    if init_error is None:
        st.caption("🟢 Trạng thái hệ thống: Đã kết nối tầng tri thức SWI-Prolog (`stress_kb.pl`).")
    else:
        st.caption(
            f"🟡 **Chế độ giả lập (Mock Mode):** Hệ thống đang chạy bằng logic Python tương đương "
            f"({init_error})"
        )

    st.divider()

    # --------------------------------------------------------------------------
    # MÀN HÌNH KHẢO SÁT (INPUT) - GOM TRONG st.form
    # --------------------------------------------------------------------------
    with st.form("dass21_survey_form"):
        st.subheader("📋 Bảng khảo sát DASS-21")
        st.write(
            "Vui lòng đọc kỹ từng câu và chọn mức độ mô tả đúng nhất tình trạng của bạn "
            "**trong 1 tuần qua**:"
        )

        answers: list[int] = []
        for idx, question in enumerate(DASS21_QUESTIONS):
            st.markdown(f"**{question}**")
            choice = st.radio(
                label=f"Câu {idx + 1}",
                options=[0, 1, 2, 3],
                format_func=lambda x: SCORE_LABELS[x],
                horizontal=True,
                label_visibility="collapsed",
                key=f"q_{idx + 1}",
            )
            answers.append(int(choice))

        st.divider()
        st.subheader("🩺 Triệu chứng thể chất / tâm lý nổi bật")
        selected_symptom = st.selectbox(
            "Chọn triệu chứng chính đi kèm (nếu có):",
            options=SYMPTOM_OPTIONS,
            index=0,
        )

        submitted = st.form_submit_button(
            "🔍 Phân tích mức độ căng thẳng",
            type="primary",
            use_container_width=True,
        )

    # --------------------------------------------------------------------------
    # MÀN HÌNH KẾT QUẢ (OUTPUT) & BỘ GIẢI THÍCH (EXPLANATION FACILITY)
    # --------------------------------------------------------------------------
    if submitted:
        total_score = sum(answers)
        result = run_inference(total_score, selected_symptom)

        st.divider()
        st.subheader("📊 Kết quả đánh giá")

        col_score, col_symptom = st.columns(2)
        with col_score:
            st.metric(label="Tổng điểm DASS-21", value=f"{result.total_score} / 63")
        with col_symptom:
            st.metric(label="Triệu chứng đi kèm", value=result.symptom)

        st.progress(min(result.total_score / 63.0, 1.0))

        render_level_alert(result.level)

        st.subheader("💡 Phương pháp thư giãn & Giải pháp đề xuất")
        if result.recommendations:
            for i, rec in enumerate(result.recommendations, start=1):
                st.markdown(f"{i}. {rec}")
        else:
            st.info("Chưa có khuyến nghị cụ thể cho tổ hợp này trong cơ sở tri thức.")

        # Bộ giải thích (dùng st.expander, không lồng button)
        with st.expander("Tại sao hệ thống đưa ra kết quả này?"):
            st.markdown(f"**Nguồn suy luận:** {'SWI-Prolog (`stress_kb.pl`)' if result.engine_mode == 'prolog' else 'Mock Mode (Python)'}")
            st.text(result.explanation)

        st.caption(
            "⚠️ *Lưu ý: Kết quả chỉ mang tính chất tham khảo sàng lọc ban đầu, "
            "không thay thế chẩn đoán y khoa từ bác sĩ hoặc chuyên gia tâm lý.*"
        )


if __name__ == "__main__":
    main()
