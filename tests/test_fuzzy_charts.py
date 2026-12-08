import unittest

from fuzzy_charts import aggregated_output_chart, input_membership_chart, output_membership_chart
from fuzzy_engine import INPUT_LEVELS, infer_stress
from questionnaire import SYMPTOM_GROUPS


class FuzzyChartsTests(unittest.TestCase):
    def test_input_line_and_intersections_follow_actual_average(self):
        for value in (0, 1/3, 2, 3):
            with self.subTest(value=value):
                spec = input_membership_chart("Biểu hiện", value)
                curves, vertical, guides, intersections = spec["layer"]
                self.assertEqual(vertical["data"]["values"], [{"x": value}])
                points = intersections["data"]["values"]
                self.assertEqual({point["term"] for point in points}, set(INPUT_LEVELS))
                self.assertTrue(all(point["x"] == value for point in points))
                for point in points:
                    self.assertIn(point, curves["data"]["values"])
                self.assertTrue(all(guide["x"] == 0 and guide["x_end"] == value
                                    for guide in guides["data"]["values"]))
        spec = input_membership_chart("Biểu hiện", 2)
        degrees = {point["term"]: point["degree"] for point in spec["layer"][3]["data"]["values"]}
        self.assertAlmostEqual(degrees["Vừa"], 2/3)
        self.assertAlmostEqual(degrees["Cao"], 1/3)

    def test_clipped_area_stops_at_activation_height(self):
        spec = output_membership_chart("Nặng", 2/3)
        rows = spec["layer"][1]["data"]["values"]
        self.assertEqual(max(row["original"] for row in rows), 1)
        self.assertEqual(max(row["degree"] for row in rows), 2/3)
        self.assertTrue(all(row["degree"] <= row["original"] for row in rows))
        self.assertEqual(spec["layer"][3]["data"]["values"], [{"degree": 2/3}])

    def test_inactive_output_has_no_filled_area(self):
        spec = output_membership_chart("Rất nặng", 0)
        self.assertTrue(all(row["degree"] == 0 for row in spec["layer"][1]["data"]["values"]))

    def test_combined_envelope_and_centroid_match_inference(self):
        result = infer_stress(dict(zip([group.key for group in SYMPTOM_GROUPS], [2, 1, 3])))
        spec = aggregated_output_chart(result)
        rows = spec["layer"][0]["data"]["values"]
        self.assertEqual([row["degree"] for row in rows], list(result.aggregated_output))
        self.assertEqual(spec["layer"][3]["data"]["values"], [{"x": result.score}])


if __name__ == "__main__":
    unittest.main()
