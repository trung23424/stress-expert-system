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


def render_stress_summary(result: FuzzyResult) -> None:
    st.subheader("Kết quả đánh giá stress")
    score_column, level_column = st.columns(2)
    score_column.metric("Chỉ số stress của mô hình", f"{result.score:.2f} / 100")
    level_column.metric("Mức stress", result.level)
    st.write(f"**Kết luận theo mô hình: {result.level}.**")


def render_advice_results(results: tuple[GroupAdviceResult, ...]) -> None:
    st.subheader("Lời khuyên theo biểu hiện")
    st.caption(
        "Nội dung tham khảo WHO/NHS; việc gán lời khuyên vào mức Vừa/Cao là thiết kế "
        "của đồ án, chưa được kiểm định."
    )
    for group in results:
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


def main() -> None:
    st.set_page_config(page_title="Đánh giá stress bằng logic mờ", page_icon="🧠", layout="centered")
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

        render_stress_summary(result)
        render_advice_results(advice_results)

        st.divider()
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
