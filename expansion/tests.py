import unittest
from evaluate import *


class Expansion(unittest.TestCase):
    def test_corr(self):
        self.assertAlmostEqual(corr([1, 2, 3], [5, 4, 3]), -1)

    def test_invalid(self):
        result = metrics([dict(gold=V, p="INVALID"), dict(gold=C, p=C)], "p")
        self.assertEqual(
            [result[k] for k in ["invalid", "coverage", "accuracy", "selective"]],
            [1, 0.5, 0.5, 1],
        )

    def test_undefined(self):
        self.assertIsNone(metrics([dict(gold=C, p=U)], "p")["selective"])

    def test_disjoint(self):
        groups = set()
        for file in sorted(Path("runs").glob("*.jsonl")):
            data = [json.loads(x) for x in file.read_text().splitlines()]
            keys = {r["group"] for r in data}
            self.assertFalse(groups & keys)
            groups.update(keys)
            self.assertTrue(all(x["gold"] in labels for x in data))
            self.assertTrue(all(x["audit"] for x in data))

    def test_external(self):
        tables = list(external())
        self.assertEqual(len(tables), 18)
        for d, items in tables:
            self.assertEqual([a["gold"] for a in items], [V, C])

    def test_bike(self):
        d, items = next(controlled("E003"))
        self.assertEqual(len(d), 731)
        self.assertTrue((d.casual + d.registered == d.cnt).all())

    def test_retail(self):
        d, items = next(controlled("E002"))
        self.assertEqual(d.lines.sum(), 541909)
        self.assertEqual(d.units.sum(), 5176450)
        self.assertAlmostEqual(d.revenue.sum(), 9747747.934, places=2)
        self.assertTrue((d[d.cancel == 1].units < 0).all())

    def test_natural(self):
        self.assertEqual(sum(len(a) for d, a in generated()), 16)


if __name__ == "__main__":
    unittest.main()
