"""Giao diện đánh giá stress bằng hệ suy luận mờ Mamdani."""

from __future__ import annotations

import streamlit as st

from advice_engine import GroupAdviceResult, infer_advice
from advice_kb import ADVICE_RULES
from fuzzy_engine import (
    INPUT_LEVELS,
    OUTPUT_LEVELS,
    RULES,
    FuzzyResult,
    infer_stress,
)
from fuzzy_charts import aggregated_output_chart, input_membership_chart, output_membership_chart
from questionnaire import SCORE_LABELS, SYMPTOM_GROUPS, calculate_group_averages


STRESS_LEVEL_ALERTS: dict[str, tuple[str, str]] = {
    "Bình thường": ("success", "🟢 **Kết luận theo mô hình: Bình thường.** Trạng thái tâm lý ổn định."),
    "Nhẹ": ("info", "🔵 **Kết luận theo mô hình: Nhẹ.** Có dấu hiệu căng thẳng nhẹ, nên điều chỉnh nhịp sinh hoạt."),
    "Vừa": ("warning", "🟠 **Kết luận theo mô hình: Vừa.** Cần chủ động áp dụng các biện pháp thư giãn và giảm tải."),
    "Nặng": ("error", "🔴 **Kết luận theo mô hình: Nặng.** Mức độ căng thẳng cao, khuyến nghị tìm sự hỗ trợ chuyên môn."),
    "Rất nặng": ("error", "🚨 **Kết luận theo mô hình: Rất nặng.** Cảnh báo mức nghiêm trọng, nên thăm khám chuyên gia sớm."),
}


def render_stress_summary(result: FuzzyResult) -> None:
    st.subheader("Kết quả đánh giá stress")
    score_column, level_column = st.columns(2)
    score_column.metric("Chỉ số stress của mô hình", f"{result.score:.2f} / 100")
    level_column.metric("Mức stress", result.level)
    st.progress(min(max(result.score / 100.0, 0.0), 1.0))

    alert_kind, alert_message = STRESS_LEVEL_ALERTS.get(
        result.level,
        ("warning", f"**Kết luận theo mô hình: {result.level}.**"),
    )
    getattr(st, alert_kind)(alert_message)


def render_advice_results(results: tuple[GroupAdviceResult, ...]) -> None:
    st.subheader("Lời khuyên theo biểu hiện")
    st.caption(
        "Nội dung tham khảo WHO/NHS; việc gán lời khuyên vào mức Vừa/Cao là thiết kế "
        "của đồ án, chưa được kiểm định."
    )
    for group in results:
        with st.container(border=True):
            st.subheader(f"{group.group_title} — {len(group.selections)} lời khuyên")
            if not group.selections:
                st.info("Chưa có lời khuyên bổ sung được chọn cho nhóm này theo bộ luật hiện tại.")
            for number, selection in enumerate(group.selections, start=1):
                advice = selection.advice
                st.markdown(f"**{number}. {advice.title}**")
                st.write(advice.content)
                st.caption("Nguồn: " + " · ".join(
                    f"[{source.title}]({source.url})" for source in advice.sources
                ))


def render_advice_explanations(results: tuple[GroupAdviceResult, ...]) -> None:
    st.subheader("6. Giải thích lựa chọn lời khuyên")
    st.write(
        "Mỗi nhóm chọn các mức có độ thuộc lớn nhất; khi hòa, áp dụng tất cả luật "
        "tương ứng và gộp lời khuyên trùng nhau."
    )
    for group in results:
        with st.expander(f"Vì sao chọn lời khuyên cho {group.group_title}?"):
            st.dataframe(
                [{"Mức": level, "Độ thuộc": group.memberships[level],
                  "Được chọn": level in group.dominant_levels} for level in INPUT_LEVELS],
                column_config={"Độ thuộc": st.column_config.NumberColumn(format="%.10f")},
                hide_index=True,
                use_container_width=True,
            )
            st.write(f"Độ thuộc lớn nhất: **{group.maximum_degree:.10f}**.")
            st.dataframe(
                [{"Luật": match.rule.id, "Mức điều kiện": match.rule.level,
                  "Độ thuộc điều kiện": match.degree,
                  "Kết quả luật": ", ".join(match.rule.advice_ids) or "Không thêm lời khuyên"}
                 for match in group.applied_rules],
                column_config={"Độ thuộc điều kiện": st.column_config.NumberColumn(format="%.10f")},
                hide_index=True,
                use_container_width=True,
            )
            if group.selections:
                st.dataframe(
                    [{"Lời khuyên": f"{selection.advice.id} — {selection.advice.title}",
                      "Các luật đề xuất": ", ".join(match.rule.id for match in selection.applied_rules)}
                     for selection in group.selections],
                    hide_index=True,
                    use_container_width=True,
                )
            st.caption(
                "So sánh trên giá trị chưa làm tròn; chênh lệch tối đa 10⁻⁹ được coi là hòa. "
                "Độ thuộc không phải xác suất hiệu quả. Luật mức Thấp trả về danh sách rỗng, "
                "không có nghĩa là không cần hỗ trợ."
            )


def render_fuzzy_explanation(result: FuzzyResult, averages: dict[str, float]) -> None:
    st.subheader("2. Mờ hóa các biểu hiện")
    st.dataframe(
        [
            {"Biểu hiện": group.title, **{
                term: result.memberships[group.key][term] for term in INPUT_LEVELS
            }}
            for group in SYMPTOM_GROUPS
        ],
        column_config={term: st.column_config.NumberColumn(format="%.3f") for term in INPUT_LEVELS},
        hide_index=True,
        use_container_width=True,
    )
    st.caption("Độ thuộc từ 0 đến 1, không phải xác suất. Các biểu hiện dùng cùng bộ hàm thuộc.")
    st.write(
        "Mỗi đường đứng đi qua điểm trung bình thực tế của biểu hiện. "
        "Các chấm là giao điểm với hàm thuộc; đường ngang chiếu độ thuộc lên trục μ."
    )
    for group in SYMPTOM_GROUPS:
        value = averages[group.key]
        st.vega_lite_chart(
            spec=input_membership_chart(f"{group.title} — x = {value:.3f}", value),
            use_container_width=True,
        )
        st.caption(" | ".join(
            f"μ {term} = {result.memberships[group.key][term]:.3f}" for term in INPUT_LEVELS
        ))

    st.subheader(f"3. Kích hoạt luật ({len(result.activated_rules)}/27 luật)")
    rows = []
    for activation in result.activated_rules:
        rule = activation.rule
        row = {"Luật": f"R{rule.number:02d}"}
        row.update({group.title: term for group, term in zip(SYMPTOM_GROUPS, rule.antecedents)})
        row.update({
            "Kết luận luật": rule.consequent,
            "Phép tính AND": "min(" + "; ".join(f"{degree:.3f}" for degree in activation.memberships) + ")",
            "Mức kích hoạt": activation.strength,
        })
        rows.append(row)
    st.dataframe(
        rows,
        column_config={"Mức kích hoạt": st.column_config.NumberColumn(format="%.3f")},
        hide_index=True,
        use_container_width=True,
    )
    st.caption("VÀ = min. Chỉ liệt kê luật có mức kích hoạt > 0, sắp xếp từ mạnh đến yếu.")

    st.subheader("4. Tổng hợp đầu ra")
    st.dataframe(
        [{"Mức stress": label, "Kích hoạt sau tổng hợp (max)": result.output_strengths[label]}
         for label in OUTPUT_LEVELS],
        column_config={"Kích hoạt sau tổng hợp (max)": st.column_config.NumberColumn(format="%.3f")},
        hide_index=True,
        use_container_width=True,
    )
    st.write(
        "Các luật cùng kết luận được ghép bằng max. Mỗi hàm thuộc đầu ra được cắt "
        "tại mức kích hoạt tương ứng; sau đó ghép năm vùng bằng max."
    )
    st.caption(
        "Mỗi đồ thị bên dưới: nét đứt xám là hàm gốc, đường ngang là mức cắt α, "
        "vùng tô màu là đầu ra sau cắt min(α, μ). Mức không được kích hoạt có α = 0."
    )
    for label in OUTPUT_LEVELS:
        strength = result.output_strengths[label]
        st.vega_lite_chart(spec=output_membership_chart(label, strength), use_container_width=True)
        st.caption(f"{label}: α = {strength:.3f}")
    st.vega_lite_chart(spec=aggregated_output_chart(result), use_container_width=True)
    st.caption(
        f"Vùng tô là kết quả ghép bằng max; đường đứng đánh dấu trọng tâm z* = {result.score:.4f}."
    )

    st.subheader("5. Giải mờ và xác định mức stress")
    st.write(
        "Chỉ số được tính bằng trọng tâm của vùng đầu ra tổng hợp. "
        "Mức kết luận là tập đầu ra có độ thuộc lớn nhất tại chỉ số đó; "
        "nếu hai mức bằng nhau, chọn mức cao hơn."
    )
    with st.expander("Chi tiết giải mờ và quy tắc kết luận"):
        st.latex(r"z^* = \frac{\int_0^{100} z\,\mu_{out}(z)\,dz}{\int_0^{100}\mu_{out}(z)\,dz}")
        st.dataframe(
            [{"Mức stress": label, "Độ thuộc tại điểm giải mờ": result.conclusion_memberships[label]}
             for label in OUTPUT_LEVELS],
            column_config={"Độ thuộc tại điểm giải mờ": st.column_config.NumberColumn(format="%.3f")},
            hide_index=True,
            use_container_width=True,
        )
        st.caption(
            "Năm đỉnh đầu ra: 0, 25, 50, 75, 100. Ranh giới chọn nhãn: 12,5; 37,5; "
            "62,5; 87,5. Tính trọng tâm trên lưới bước 0,1; chỉ làm tròn khi hiển thị. "
            "Độ thuộc tại điểm giải mờ khác với mức kích hoạt luật."
        )


def render_architecture_sidebar() -> None:
    """Hiển thị tóm tắt chi tiết kiến trúc Hệ chuyên gia để giảng viên theo dõi và nhóm vấn đáp."""
    with st.sidebar:
        st.header("🏛️ Kiến trúc Hệ chuyên gia")
        st.markdown(
            "Hệ thống áp dụng mô hình **Suy luận mờ Mamdani** để đánh giá mức độ căng thẳng "
            "và đề xuất giải pháp can thiệp theo từng nhóm biểu hiện."
        )

        st.markdown(
            "**1. Thu thập dữ liệu đầu vào (Input)**\n"
            "- **9 câu hỏi** (thang `0–3`), chia đều vào **3 nhóm biểu hiện**: "
            "*Khó thư giãn*, *Dễ kích động*, *Căng thẳng kéo dài*.\n"
            "- Bắt buộc trả lời đủ 9 câu; tính trung bình cộng $x \\in [0, 3]$ cho từng nhóm "
            "(trọng số các câu bằng nhau, giữ nguyên độ chính xác khi suy luận)."
        )

        st.markdown(
            "**2. Cơ sở tri thức (Knowledge Base)**\n"
            "- **27 luật mờ đánh giá stress ($3^3$):** Phủ đủ mọi tổ hợp 3 nhóm "
            "(`Thấp=0`, `Vừa=1`, `Cao=2`). Tổng chỉ số `0..6` ánh xạ vào 5 mức đầu ra: "
            "`0 → Bình thường`, `1 → Nhẹ`, `2–3 → Vừa`, `4–5 → Nặng`, `6 → Rất nặng`.\n"
            "- **9 luật chọn lời khuyên ($3 \\times 3$):** Chọn theo mức độ thuộc trội nhất "
            "của từng nhóm (mức `Thấp` không thêm lời khuyên; nếu hòa trong sai số $10^{-9}$ "
            "sẽ gộp tất cả luật tương ứng). Nội dung tham khảo **WHO** & **NHS**."
        )

        st.markdown(
            "**3. Động cơ suy diễn Mamdani (Inference Engine)**\n"
            "- **Mờ hóa đầu vào ($x \\in [0, 3]$):**\n"
            "  - `Thấp`: vai giảm từ `1` (tại `0`) về `0` (tại `1.5`).\n"
            "  - `Vừa`: tam giác đỉnh `1` (tại `1.5`), chân `[0, 3]`.\n"
            "  - `Cao`: vai tăng từ `0` (tại `1.5`) lên `1` (tại `3`).\n"
            "- **Kích hoạt & Kéo theo:** Phép `AND = min`, cắt hàm thuộc đầu ra bằng `min(α, μ)`.\n"
            "- **Tổng hợp (Aggregation):** Ghép các vùng đầu ra cùng/khác nhãn bằng toán tử `max`.\n"
            "- **Giải mờ (Centroid):** 5 tập mờ đầu ra có đỉnh tại `0, 25, 50, 75, 100` "
            "(ranh giới `12.5; 37.5; 62.5; 87.5`). Tính trọng tâm $z^*$ trên lưới bước `0.1` "
            "(`1001` điểm); nếu độ thuộc tại $z^*$ bằng nhau, chọn mức cao hơn."
        )

        st.markdown(
            "**4. Bộ giải thích & Giao diện (Explanation & UI)**\n"
            "- **Tại sao dùng Logic mờ?** Xử lý mượt vùng ranh giới cảm xúc thay vì ngưỡng cứng `if-else`.\n"
            "- **Tại sao lời khuyên dựa theo nhóm?** Hai người cùng mức stress tổng nhưng khác triệu chứng "
            "trội cần giải pháp khác nhau; mức stress tổng dùng để cảnh báo mức độ nghiêm trọng chung.\n"
            "- Tách **Tab 1 (Kết quả + Thẻ cảnh báo màu + Lời khuyên)** và **Tab 2 (Giải thích 6 bước "
            "kèm 9 biểu đồ Vega-Lite & công thức $z^*$)**."
        )

        st.divider()
        st.caption(
            "Đồ án môn Hệ chuyên gia — Mô hình tự xây dựng phục vụ học tập, "
            "chưa kiểm định lâm sàng và không thay thế chẩn đoán y khoa."
        )


def main() -> None:
    st.set_page_config(page_title="Đánh giá stress bằng logic mờ", page_icon="🧠", layout="centered")
    render_architecture_sidebar()
    st.title("🧠 Đánh giá stress bằng logic mờ")
    st.write("Trả lời 9 câu hỏi thuộc 3 nhóm biểu hiện để đánh giá stress theo năm mức.")
    st.caption(
        "Mô hình và bộ câu hỏi tự xây dựng cho đồ án, chưa được kiểm định; "
        "kết quả không thay thế chẩn đoán chuyên môn."
    )

    with st.form("stress_symptom_survey"):
        st.write(
            "Chọn mức độ mô tả đúng nhất tình trạng của bạn **trong 1 tuần qua**. "
            "Mỗi câu chọn một mức từ 0 (Không đúng) đến 3 (Hoàn toàn đúng)."
        )
        answers: dict[str, list[int | None]] = {}
        question_number = 0
        for group_number, group in enumerate(SYMPTOM_GROUPS, start=1):
            st.subheader(f"{group_number}. {group.title}")
            st.caption(group.description)
            group_answers: list[int | None] = []
            for index, question in enumerate(group.questions):
                question_number += 1
                group_answers.append(st.radio(
                    label=f"Câu {question_number}. {question}",
                    options=list(SCORE_LABELS),
                    index=None,
                    format_func=lambda value: SCORE_LABELS[value],
                    horizontal=True,
                    key=f"stress_{group.key}_{index}",
                ))
            answers[group.key] = group_answers
            st.divider()
        submitted = st.form_submit_button("Đánh giá mức độ stress", type="primary", use_container_width=True)

    if submitted:
        try:
            averages = calculate_group_averages(answers)
            result = infer_stress(averages)
            advice_results = infer_advice(result.memberships)
        except ValueError as exc:
            st.warning(str(exc))
            return

        result_tab, explanation_tab = st.tabs([
            "📊 Kết quả & Lời khuyên",
            "🔍 Giải thích suy luận mờ (6 bước)",
        ])

        with result_tab:
            render_stress_summary(result)
            render_advice_results(advice_results)

        with explanation_tab:
            st.subheader("Giải thích kết quả")
            st.subheader("1. Điểm trung bình theo biểu hiện")
            for column, group in zip(st.columns(len(SYMPTOM_GROUPS)), SYMPTOM_GROUPS):
                column.metric(group.title, f"{averages[group.key]:.2f} / 3")
            with st.expander("Xem cách tính điểm trung bình"):
                for group in SYMPTOM_GROUPS:
                    values = answers[group.key]
                    expression = " + ".join(str(value) for value in values)
                    st.write(f"**{group.title}:** ({expression}) ÷ {len(values)} = {averages[group.key]:.2f}")
                st.caption("Các câu có trọng số bằng nhau; giá trị đầy đủ được dùng cho suy luận.")
            render_fuzzy_explanation(result, averages)
            render_advice_explanations(advice_results)

    with st.expander("Xem toàn bộ 27 luật của mô hình"):
        st.dataframe([
            {"Luật": f"R{rule.number:02d}", **{
                group.title: term for group, term in zip(SYMPTOM_GROUPS, rule.antecedents)
            }, "Kết luận": rule.consequent}
            for rule in RULES
        ], hide_index=True, use_container_width=True)

    with st.expander("Xem toàn bộ 9 luật chọn lời khuyên"):
        titles = {group.key: group.title for group in SYMPTOM_GROUPS}
        st.dataframe([
            {"Luật": rule.id, "Biểu hiện": titles[rule.group_key], "Mức trội": rule.level,
             "Lời khuyên": ", ".join(rule.advice_ids) or "Không thêm lời khuyên"}
            for rule in ADVICE_RULES
        ], hide_index=True, use_container_width=True)


if __name__ == "__main__":
    main()
