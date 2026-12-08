import math
import unittest
from itertools import product

from fuzzy_engine import OUTPUT_LEVELS, RULES, centroid, classify_score, fuzzify, infer_stress, output_memberships
from questionnaire import SYMPTOM_GROUPS


def inputs(*values):
    return dict(zip((group.key for group in SYMPTOM_GROUPS), values))


class FuzzyEngineTests(unittest.TestCase):
    def test_input_memberships_at_reference_points(self):
        for value, expected in (
            (0, (1, 0, 0)), (1, (1/3, 2/3, 0)),
            (1.5, (0, 1, 0)), (2, (0, 2/3, 1/3)), (3, (0, 0, 1)),
        ):
            with self.subTest(value=value):
                for actual, target in zip(fuzzify(value).values(), expected):
                    self.assertAlmostEqual(actual, target)

    def test_rejects_invalid_input(self):
        for value in (-1, 3.1, math.nan, math.inf, None, "2", True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                infer_stress(inputs(value, 1, 2))
        with self.assertRaises(ValueError):
            infer_stress({})

    def test_all_27_rules_match_proposed_tables(self):
        # Rows: khó thư giãn; columns: dễ kích động; layers: căng thẳng kéo dài.
        expected = (
            ((0, 1, 2), (1, 2, 2), (2, 2, 3)),
            ((1, 2, 2), (2, 2, 3), (2, 3, 3)),
            ((2, 2, 3), (2, 3, 3), (3, 3, 4)),
        )
        self.assertEqual(len(RULES), 27)
        self.assertEqual(len({rule.antecedents for rule in RULES}), 27)
        for a, b, c in product(range(3), repeat=3):
            with self.subTest(indices=(a, b, c)):
                result = infer_stress(inputs(a * 1.5, b * 1.5, c * 1.5))
                self.assertEqual(len(result.activated_rules), 1)
                activation = result.activated_rules[0]
                self.assertEqual(activation.strength, 1)
                self.assertEqual(activation.rule.consequent, OUTPUT_LEVELS[expected[c][a][b]])
                self.assertEqual(result.level, activation.rule.consequent)

    def test_worked_example_min_and_max_aggregation(self):
        result = infer_stress(inputs(2, 1, 3))
        self.assertEqual(len(result.activated_rules), 4)
        self.assertAlmostEqual(result.output_strengths["Vừa"], 1/3)
        self.assertAlmostEqual(result.output_strengths["Nặng"], 2/3)
        for label in ("Bình thường", "Nhẹ", "Rất nặng"):
            self.assertEqual(result.output_strengths[label], 0)
        self.assertEqual(result.level, "Nặng")
        # At z=50, Vừa reaches 1 but must be clipped to 1/3.
        self.assertAlmostEqual(result.aggregated_output[500], 1/3)
        self.assertAlmostEqual(result.aggregated_output[750], 2/3)
        self.assertTrue(all(0 <= height <= 1 for height in result.aggregated_output))

    def test_centroid_uses_area_not_winning_rule(self):
        # Exact centroid of a right triangle on [0, 25].
        self.assertAlmostEqual(centroid((0, 25), (1, 0)), 25/3)
        self.assertAlmostEqual(centroid((75, 100), (0, 1)), 100 - 25/3)
        with self.assertRaises(ValueError):
            centroid((0, 100), (0, 0))
        self.assertAlmostEqual(infer_stress(inputs(0, 0, 0)).score, 25/3)
        self.assertAlmostEqual(infer_stress(inputs(3, 3, 3)).score, 100 - 25/3)
        self.assertAlmostEqual(infer_stress(inputs(1.5, 1.5, 1.5)).score, 50)
        # A blend must lie between the centers, not jump to the winning peak.
        score = infer_stress(inputs(2, 1, 3)).score
        self.assertGreater(score, 62.5)
        self.assertLess(score, 75)

    def test_output_partition_and_centers(self):
        for index, label in enumerate(OUTPUT_LEVELS):
            values = output_memberships(index * 25)
            self.assertEqual(values[label], 1)
            self.assertEqual(sum(values.values()), 1)

    def test_final_label_boundaries_and_ties(self):
        for index, boundary in enumerate((12.5, 37.5, 62.5, 87.5)):
            with self.subTest(boundary=boundary):
                self.assertEqual(classify_score(boundary - 1e-6), OUTPUT_LEVELS[index])
                self.assertEqual(classify_score(boundary), OUTPUT_LEVELS[index + 1])
                self.assertEqual(classify_score(boundary + 1e-6), OUTPUT_LEVELS[index + 1])

    def test_all_attainable_average_profiles_have_finite_output_and_nondecreasing_labels(self):
        # Three 0..3 integer answers produce only these ten averages per group.
        profiles = {
            indices: infer_stress(inputs(*(index / 3 for index in indices)))
            for indices in product(range(10), repeat=3)
        }
        for indices, result in profiles.items():
            self.assertTrue(math.isfinite(result.score))
            self.assertTrue(0 <= result.score <= 100)
            self.assertGreater(len(result.activated_rules), 0)
            for axis in range(3):
                if indices[axis] < 9:
                    increased = list(indices)
                    increased[axis] += 1
                    self.assertGreaterEqual(
                        OUTPUT_LEVELS.index(profiles[tuple(increased)].level),
                        OUTPUT_LEVELS.index(result.level),
                    )


if __name__ == "__main__":
    unittest.main()
