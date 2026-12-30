"""Regressions for embedded excerpt."""

import json
import unittest
from pathlib import Path

from crosstextsieve import analyze

ROOT = Path(__file__).resolve().parents[1] / "examples"


def example(name="embedded_excerpt"):
    return json.loads((ROOT / (name + ".json")).read_text(encoding="utf-8"))


class EmbeddedExcerptTests(unittest.TestCase):
    def test_published_report_and_input_stability(self):
        data = example()
        self.assertEqual(analyze(data, ROOT), example("embedded_excerpt.report"))
        self.assertEqual(data, example())

    def test_excerpt_below_jaccard_threshold(self):
        result = analyze(example(), ROOT)
        item = result["details"]["matches"][0]
        self.assertEqual(item["left_contained"], 1)
        self.assertAlmostEqual(item["right_contained"], 1 / 3)
        self.assertAlmostEqual(item["similarity"], 1 / 3)
        data = example()
        del data["min_containment"]
        self.assertTrue(analyze(data, ROOT)["ok"])

    def test_direction_and_unit_change(self):
        data = example()
        data["left"], data["right"] = data["right"], data["left"]
        item = analyze(data, ROOT)["details"]["matches"][0]
        self.assertEqual(item["right_contained"], 1)
        self.assertTrue(analyze(dict(data, unit="word"), ROOT)["ok"])

    def test_casefold_and_unicode_compatibility(self):
        data = example()
        data["left"][0]["text"] = "Ａ B-1"
        data["right"][0]["text"] = "ab1"
        self.assertEqual(analyze(data, ROOT)["summary"]["exact_normalized"], 1)

    def test_invalid_modes_and_thresholds(self):
        for extra in [
            {"unit": None},
            {"unit": "byte"},
            {"min_containment": False},
            {"min_containment": 0},
            {"min_containment": 1.01},
        ]:
            with self.assertRaises(ValueError):
                analyze({**example(), **extra}, ROOT)
