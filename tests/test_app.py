import importlib.util
from pathlib import Path
import unittest


HAS_STREAMLIT = importlib.util.find_spec("streamlit") is not None
if HAS_STREAMLIT:
    from streamlit.testing.v1 import AppTest


@unittest.skipUnless(HAS_STREAMLIT, "Cần cài Streamlit để kiểm thử giao diện.")
class SurveyAppTests(unittest.TestCase):
    def setUp(self):
        path = Path(__file__).resolve().parents[1] / "app.py"
        self.app = AppTest.from_file(str(path)).run(timeout=20)
        self.assertEqual(len(self.app.exception), 0)

    def submit(self, scores):
        for radio, score in zip(self.app.radio, scores):
            radio.set_value(score)
        self.app.button[0].click().run(timeout=20)
        self.assertEqual(len(self.app.exception), 0)

    def test_unanswered_questions_do_not_produce_a_conclusion(self):
        self.assertEqual(len(self.app.radio), 9)
        self.assertTrue(all(radio.value is None for radio in self.app.radio))
        self.app.button[0].click().run(timeout=20)
        self.assertEqual(len(self.app.exception), 0)
        self.assertEqual(len(self.app.warning), 1)
        self.assertEqual(len(self.app.metric), 0)
        self.assertNotIn("Lời khuyên theo biểu hiện", [heading.value for heading in self.app.subheader])

    def test_zero_and_maximum_answers(self):
        for score, level, index in ((0, "Bình thường", "8.33 / 100"), (3, "Rất nặng", "91.67 / 100")):
            with self.subTest(score=score):
                self.submit([score] * 9)
                metrics = {metric.label: metric.value for metric in self.app.metric}
                self.assertEqual(metrics["Mức stress"], level)
                self.assertEqual(metrics["Chỉ số stress của mô hình"], index)
                count = 0 if score == 0 else 3
                headings = [heading.value for heading in self.app.subheader]
                for group in ("Khó thư giãn", "Dễ kích động", "Căng thẳng kéo dài"):
                    self.assertIn(f"{group} — {count} lời khuyên", headings)
                if score == 0:
                    self.assertEqual(len(self.app.info), 3)

    def test_mixed_answers_show_full_trace(self):
        self.submit([2] * 3 + [1] * 3 + [3] * 3)
        metrics = {metric.label: metric.value for metric in self.app.metric}
        self.assertEqual(metrics["Mức stress"], "Nặng")
        self.assertEqual(metrics["Chỉ số stress của mô hình"], "65.91 / 100")
        self.assertEqual(metrics["Khó thư giãn"], "2.00 / 3")
        self.assertEqual(metrics["Dễ kích động"], "1.00 / 3")
        self.assertEqual(metrics["Căng thẳng kéo dài"], "3.00 / 3")
        headings = [heading.value for heading in self.app.subheader]
        self.assertIn("3. Kích hoạt luật (4/27 luật)", headings)
        self.assertIn("5. Giải mờ và xác định mức stress", headings)
        self.assertIn("Lời khuyên theo biểu hiện", headings)
        self.assertIn("Khó thư giãn — 2 lời khuyên", headings)
        self.assertIn("Dễ kích động — 2 lời khuyên", headings)
        self.assertIn("Căng thẳng kéo dài — 3 lời khuyên", headings)
        # Three inputs, five clipped outputs and the combined envelope are visible.
        charts = self.app.get("vega_lite_chart") + self.app.get("arrow_vega_lite_chart")
        self.assertEqual(len(charts), 9)
        self.assertNotIn("Xem đồ thị hàm thuộc và vùng tổng hợp", [item.label for item in self.app.expander])
        # Results and every advice group must precede explanations and charts.
        self.assertLess(headings.index("Kết quả đánh giá stress"), headings.index("Lời khuyên theo biểu hiện"))
        self.assertLess(headings.index("Căng thẳng kéo dài — 3 lời khuyên"), headings.index("Giải thích kết quả"))
        self.assertLess(headings.index("Giải thích kết quả"), headings.index("1. Điểm trung bình theo biểu hiện"))
        self.assertEqual([metric.label for metric in self.app.metric[:2]],
                         ["Chỉ số stress của mô hình", "Mức stress"])
        nodes = list(self.app)
        last_advice = next(i for i, node in enumerate(nodes)
                           if node.type == "subheader" and node.value == "Căng thẳng kéo dài — 3 lời khuyên")
        explanation_nodes = [i for i, node in enumerate(nodes)
                             if node.type in ("dataframe", "arrow_data_frame", "vega_lite_chart", "arrow_vega_lite_chart", "expander")]
        self.assertTrue(all(index > last_advice for index in explanation_nodes))

    def test_advice_worked_example_and_rule_trace(self):
        self.submit([3] * 3 + [0] * 3 + [1] * 3)
        headings = [heading.value for heading in self.app.subheader]
        self.assertIn("Khó thư giãn — 3 lời khuyên", headings)
        self.assertIn("Dễ kích động — 0 lời khuyên", headings)
        self.assertIn("Căng thẳng kéo dài — 2 lời khuyên", headings)
        trace = next(item for item in self.app.expander if item.label == "Vì sao chọn lời khuyên cho Dễ kích động?")
        rules = trace.dataframe[1].value
        self.assertEqual(rules.iloc[0]["Luật"], "R_KD_LOW")
        self.assertEqual(rules.iloc[0]["Kết quả luật"], "Không thêm lời khuyên")
        sources = [item.value for item in self.app.caption if item.value.startswith("Nguồn:")]
        self.assertEqual(len(sources), 5)

    def test_synthetic_tie_renders_all_advice_and_shared_provenance(self):
        # Exact ties cannot be reached with three integer answers per group.
        # Render the advice component separately using the exact fuzzy boundary.
        app = AppTest.from_string('''
from advice_engine import infer_advice
from app import render_advice_results, render_advice_explanations
from fuzzy_engine import fuzzify
from questionnaire import SYMPTOM_GROUPS
results = infer_advice({group.key: fuzzify(2.25) for group in SYMPTOM_GROUPS})
render_advice_results(results)
render_advice_explanations(results)
''').run(timeout=20)
        self.assertEqual(len(app.exception), 0)
        for group in ("Khó thư giãn", "Dễ kích động", "Căng thẳng kéo dài"):
            self.assertIn(f"{group} — 4 lời khuyên", [heading.value for heading in app.subheader])
        trace = next(item for item in app.expander if item.label == "Vì sao chọn lời khuyên cho Khó thư giãn?")
        self.assertEqual(trace.dataframe[2].value.iloc[0]["Các luật đề xuất"], "R_TG_MED, R_TG_HIGH")


if __name__ == "__main__":
    unittest.main()
