"""Check the benchmark protocol and archived replay independently of Ollama."""

import json, unittest
from v2.evaluate import P, metrics, reference, combine, V, C, S, U, oracle, evidence
from v2.compiler import execute
from engine import read


class ReplayTests(unittest.TestCase):
    def test_rates(self):
        rows = [
            dict(gold=x, predictions={"judge": y})
            for x, y in [(V, V), (C, V), (U, U), (S, C)]
        ]
        s = metrics(rows, "judge")
        self.assertEqual(s["false_verification_rate"], 1 / 3)
        self.assertEqual(s["false_discovery"], 0.5)
        self.assertEqual(s["coverage"], 0.75)
        self.assertEqual(s["selective"], 1 / 3)
        self.assertEqual(s["abstention"], 0.25)

    def test_compound(self):
        self.assertEqual(combine([V, U]), U)
        self.assertEqual(combine([V, C]), C)
        self.assertEqual(combine([C, U]), C)
        self.assertEqual(combine([S, S]), S)

    def test_frozen_manifest(self):
        rows = json.loads((P / "fixtures/heldout.json").read_text())
        self.assertEqual(len(set(x["id"] for x in rows)), 32)
        self.assertEqual(len(set(x["group"] for x in rows)), 16)
        self.assertEqual(len(set(x["text"] for x in rows)), 32)
        self.assertTrue(
            all(len(x["plans"]) == 2 for x in rows if x["group"] == "compound")
        )

    def test_report_integrity(self):
        data = json.loads((P / "fixtures/natural.json").read_text())
        self.assertEqual(len(data), 16)
        for key in {r["dataset"] for r in data}:
            source = json.loads((P / "reports" / (key + ".json")).read_text())
            self.assertEqual(
                [r["text"] for r in data if r["dataset"] == key],
                list(json.loads(source["response"]).values()),
            )
            self.assertIn(
                (P / "fixtures" / (key + ".csv")).read_text(),
                source["request"]["prompt"],
            )

    def test_wrong_trace(self):
        a = dict(
            source="data",
            operation="sum",
            variables=["x"],
            rows=[0, 2],
            actual=4,
            verdict=V,
        )
        self.assertFalse(
            evidence([a], [dict(rows=[0, 1], actual=4, verdict=V)], [["sum", "x", ""]])
        )
