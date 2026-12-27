import json, unittest
from unittest.mock import patch
from engine import read, V, C, S, U
from v2.compiler import execute, semantic_audit, prompt


class CompilerTests(unittest.TestCase):
    d = read("zone,weight_kg,grade\nNorth,5,A\nSouth,9,B\nNorth,11,B")

    def rec(self, **kwargs):
        return dict(
            dict(
                op="sum",
                field="weight_kg",
                other="",
                filters=[],
                expected="25",
                unit="kg",
                denominator="",
            ),
            **kwargs
        )

    def response(self, *plans):
        return dict(response=json.dumps({"claims": plans}), done_reason="stop")

    def runone(self, text, **kwargs):
        return execute(self.d, text, self.response(self.rec(**kwargs)))[0]

    def test_trace(self):
        a = self.runone(
            "North total weight was 16 kg",
            expected="16",
            filters=[dict(field="zone", operator="=", value="North")],
        )
        self.assertEqual((a["rows"], a["verdict"]), ([0, 2], V))
        self.assertEqual(
            a["semantic"]["canonical"], "sum weight_kg where zone=North is 16"
        )
        self.assertEqual(a["semantic"]["source"], self.d.attrs["source"])

    def test_accidental_count(self):
        a = self.runone(
            "The dataset contains 3 rows",
            op="count",
            field="zone",
            expected="3",
            unit="number",
        )
        self.assertEqual(a["verdict"], U)
        self.assertIsNone(a["actual"])

    def test_unit(self):
        self.assertEqual(
            self.runone("Total weight is 25 litres", unit="l")["verdict"], U
        )

    def test_den(self):
        a = self.runone(
            "Grade B represented 66.67% using denominator 4",
            op="share",
            field="grade",
            other="B",
            expected="66.67",
            unit="percent",
            denominator="4",
        )
        self.assertEqual(a["verdict"], C)
        self.assertEqual(a["steps"][0]["denominator"], 3)

    def test_dropped(self):
        self.assertEqual(
            self.runone("Weight totals 25 kg and average is 8 kg")["verdict"], U
        )

    def test_compound(self):
        out = execute(
            self.d,
            "Weight totals 25 kg and median is 9 kg",
            self.response(self.rec(), self.rec(op="median", expected="9")),
        )
        self.assertEqual([x["verdict"] for x in out], [V, V])

    def test_malicious(self):
        for bad in [
            dict(field="other"),
            dict(expected="NaN"),
            dict(op="exec"),
            dict(
                filters=[
                    dict(field="zone", operator="=", value="North; sum weight_kg is 25")
                ]
            ),
            dict(code="import os"),
        ]:
            self.assertEqual(self.runone("25 kg", **bad)["verdict"], U)

    def test_model_down(self):
        with patch("v2.compiler.interpret", side_effect=ConnectionError()):
            self.assertEqual(
                semantic_audit(self.d, "Weight totals 25 kg")[0]["verdict"], U
            )

    def test_fail_closed(self):
        for x in [
            dict(response="[]", done_reason="stop"),
            dict(response="{}", done_reason="length"),
            dict(response="oops", done_reason="stop"),
        ]:
            self.assertEqual(execute(self.d, "x", x)[0]["verdict"], U)

    def test_prompt(self):
        self.assertNotIn("North,5", prompt(self.d, "short claim"))

    def test_unresolved(self):
        for op, v in [("ambiguous", U), ("unsupported", S)]:
            self.assertEqual(self.runone("Unknown", op=op)["verdict"], v)
