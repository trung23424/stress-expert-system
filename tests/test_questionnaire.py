import unittest

from questionnaire import SYMPTOM_GROUPS, calculate_group_averages


class GroupAveragesTests(unittest.TestCase):
    def answers(self, value=0):
        return {group.key: [value] * len(group.questions) for group in SYMPTOM_GROUPS}

    def test_scale_endpoints(self):
        for score in (0, 3):
            with self.subTest(score=score):
                result = calculate_group_averages(self.answers(score))
                self.assertEqual(set(result.values()), {float(score)})

    def test_independent_groups_and_unrounded_averages(self):
        answers = dict(zip(
            [group.key for group in SYMPTOM_GROUPS],
            [[1, 2, 3], [0, 1, 1], [2, 3, 3]],
        ))
        result = calculate_group_averages(answers)
        self.assertEqual(result["difficulty_relaxing"], 2.0)
        self.assertEqual(result["irritability"], 2 / 3)
        self.assertEqual(result["persistent_tension"], 8 / 3)

    def test_incomplete_or_invalid_answers_are_rejected(self):
        key = SYMPTOM_GROUPS[0].key
        for values in ([0, None, 2], [0, 1], [0, 1, 2, 3], [-1, 1, 2],
                       [4, 1, 2], [True, 1, 2], [1.5, 1, 2], ["1", 1, 2]):
            with self.subTest(values=values):
                answers = self.answers()
                answers[key] = values
                with self.assertRaises(ValueError):
                    calculate_group_averages(answers)

    def test_missing_or_unknown_group_is_rejected(self):
        answers = self.answers()
        answers.pop(SYMPTOM_GROUPS[0].key)
        with self.assertRaises(ValueError):
            calculate_group_averages(answers)
        answers = self.answers()
        answers["unknown"] = [0, 0, 0]
        with self.assertRaises(ValueError):
            calculate_group_averages(answers)


if __name__ == "__main__":
    unittest.main()
