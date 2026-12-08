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

    def test_zero_and_maximum_answers(self):
        for score, level, index in ((0, "Bình thường", "8.33 / 100"), (3, "Rất nặng", "91.67 / 100")):
            with self.subTest(score=score):
                self.submit([score] * 9)
                metrics = {metric.label: metric.value for metric in self.app.metric}
                self.assertEqual(metrics["Mức stress"], level)
                self.assertEqual(metrics["Chỉ số stress của mô hình"], index)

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
        self.assertIn("5. Giải mờ và kết luận", headings)
        # Three inputs, five clipped outputs and the combined envelope are visible.
        charts = self.app.get("vega_lite_chart") + self.app.get("arrow_vega_lite_chart")
        self.assertEqual(len(charts), 9)
        self.assertNotIn("Xem đồ thị hàm thuộc và vùng tổng hợp", [item.label for item in self.app.expander])


if __name__ == "__main__":
    unittest.main()
