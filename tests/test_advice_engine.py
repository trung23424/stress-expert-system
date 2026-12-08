from dataclasses import replace
from itertools import product
import math
import unittest

from advice_engine import infer_advice
from advice_kb import ADVICE_ITEMS, ADVICE_RULES
from fuzzy_engine import fuzzify, infer_stress
from questionnaire import SYMPTOM_GROUPS


def memberships(*values):
    return {group.key: fuzzify(value) for group, value in zip(SYMPTOM_GROUPS, values)}


def selected_ids(result):
    return tuple(selection.advice.id for selection in result.selections)


class AdviceEngineTests(unittest.TestCase):
    def test_knowledge_base_has_sourced_content_and_valid_references(self):
        self.assertEqual(len(ADVICE_ITEMS), 12)
        self.assertEqual(len({item.id for item in ADVICE_ITEMS}), 12)
        self.assertEqual(len(ADVICE_RULES), 9)
        referenced = {advice_id for rule in ADVICE_RULES for advice_id in rule.advice_ids}
        self.assertEqual(referenced, {item.id for item in ADVICE_ITEMS})
        for item in ADVICE_ITEMS:
            self.assertTrue(item.title and item.content and item.sources)
            self.assertTrue(all(source.title and source.url.startswith("https://") for source in item.sources))

    def test_low_medium_high_recommendations_and_empty_rule_trace(self):
        results = infer_advice(memberships(0, 1.5, 3))
        self.assertEqual(selected_ids(results[0]), ())
        self.assertEqual(results[0].applied_rules[0].rule.id, "R_TG_LOW")
        self.assertEqual(results[0].applied_rules[0].degree, 1)
        self.assertEqual(selected_ids(results[1]), ("KD01", "KD02"))
        self.assertEqual(selected_ids(results[2]), ("CT01", "CT03", "CT04"))

    def test_medium_high_tie_keeps_four_items_and_both_provenances(self):
        results = infer_advice(memberships(2.25, 2.25, 2.25))
        for result, prefix in zip(results, ("TG", "KD", "CT")):
            self.assertEqual(result.dominant_levels, ("Vừa", "Cao"))
            self.assertEqual(selected_ids(result), tuple(f"{prefix}0{index}" for index in range(1, 5)))
            common = result.selections[0]
            self.assertEqual(tuple(match.rule.id for match in common.applied_rules),
                             (f"R_{prefix}_MED", f"R_{prefix}_HIGH"))
            self.assertTrue(all(match.degree == 0.5 for match in common.applied_rules))

    def test_low_medium_tie_still_selects_medium_advice(self):
        result = infer_advice(memberships(0.75, 0, 0))[0]
        self.assertEqual(result.dominant_levels, ("Thấp", "Vừa"))
        self.assertEqual(selected_ids(result), ("TG01", "TG02"))
        self.assertEqual(len(result.applied_rules), 2)

    def test_absolute_tolerance_without_rounding_or_requiring_normalization(self):
        data = memberships(0, 0, 0)
        key = SYMPTOM_GROUPS[0].key
        data[key] = {"Thấp": 0, "Vừa": 0.5, "Cao": 0.5 + 5e-10}
        result = infer_advice(data)[0]
        self.assertEqual(result.dominant_levels, ("Vừa", "Cao"))
        self.assertEqual(result.maximum_degree, 0.5 + 5e-10)
        data[key]["Cao"] = 0.5 + 2e-9
        self.assertEqual(infer_advice(data)[0].dominant_levels, ("Cao",))
        data[key] = {"Thấp": 0.1, "Vừa": 0.8, "Cao": 0.7}
        self.assertEqual(infer_advice(data)[0].dominant_levels, ("Vừa",))

    def test_rule_order_does_not_change_content_or_trace(self):
        data = memberships(2.25, 0.75, 3)
        self.assertEqual(infer_advice(data), infer_advice(data, rules=tuple(reversed(ADVICE_RULES))))

    def test_groups_are_independent_and_input_is_not_modified(self):
        data = memberships(1, 1, 1)
        original = {key: dict(value) for key, value in data.items()}
        before = infer_advice(data)
        self.assertEqual(data, original)
        data[SYMPTOM_GROUPS[0].key] = fuzzify(3)
        after = infer_advice(data)
        self.assertNotEqual(before[0], after[0])
        self.assertEqual(before[1:], after[1:])

    def test_missing_unknown_and_invalid_memberships_are_rejected(self):
        for invalid in (None, {}, {"unknown": fuzzify(1)}):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                infer_advice(invalid)
        key = SYMPTOM_GROUPS[0].key
        for degrees in (None, {}, {"Thấp": 1}, {"Thấp": 0, "Vừa": 0, "Cao": 0}):
            data = memberships(0, 0, 0)
            data[key] = degrees
            with self.subTest(degrees=degrees), self.assertRaises(ValueError):
                infer_advice(data)
        for invalid in (None, True, "0.5", -0.1, 1.1, math.nan, math.inf):
            data = memberships(0, 0, 0)
            data[key]["Vừa"] = invalid
            with self.subTest(value=invalid), self.assertRaises(ValueError):
                infer_advice(data)

    def test_invalid_rules_do_not_silently_return_empty_advice(self):
        for rules in (
            (), ADVICE_RULES[:-1], ADVICE_RULES + (ADVICE_RULES[0],),
            (replace(ADVICE_RULES[0], advice_ids=("unknown",)), *ADVICE_RULES[1:]),
            (replace(ADVICE_RULES[0], advice_ids=("KD01",)), *ADVICE_RULES[1:]),
            (replace(ADVICE_RULES[0], level="unknown"), *ADVICE_RULES[1:]),
        ):
            with self.subTest(rules=rules), self.assertRaises(ValueError):
                infer_advice(memberships(0, 0, 0), rules=rules)

    def test_worked_example_uses_existing_fuzzy_result(self):
        stress = infer_stress(dict(zip((group.key for group in SYMPTOM_GROUPS), (3, 0, 1))))
        results = infer_advice(stress.memberships)
        self.assertEqual(tuple(len(result.selections) for result in results), (3, 0, 2))
        self.assertEqual(selected_ids(results[0]), ("TG01", "TG03", "TG04"))
        self.assertEqual(selected_ids(results[2]), ("CT01", "CT02"))

    def test_all_1000_attainable_profiles_match_the_dominant_level_regions(self):
        for indices in product(range(10), repeat=3):
            values = tuple(index / 3 for index in indices)
            results = infer_advice(memberships(*values))
            for result, value, prefix in zip(results, values, ("TG", "KD", "CT")):
                expected = () if value < 0.75 else (
                    (f"{prefix}01", f"{prefix}02") if value < 2.25 else
                    (f"{prefix}01", f"{prefix}03", f"{prefix}04")
                )
                self.assertEqual(selected_ids(result), expected, msg=str(indices))
                self.assertEqual(len(result.dominant_levels), 1)


if __name__ == "__main__":
    unittest.main()
