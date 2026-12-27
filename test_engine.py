import unittest
from engine import *


class Tests(unittest.TestCase):
    d = read("year,team,x,y\n1,A,2,1\n2,B,4,2\n3,A,6,3\n")

    def test_operations(self):
        for t in [
            "top x by team is A",
            "correlation x y is 1",
            "ratio x y is 2",
            "difference x y is 2",
            "mean x where year>=2 is 5",
            "change x by year is 200%",
            "trend x by year is up",
            "median x is 4",
            "share team=A is 66.67%",
        ]:
            with self.subTest(t=t):
                self.assertEqual(
                    audit(self.d, t)[0]["verdict"], U if t.startswith("top") else V
                )

    def test_chain(self):
        a = audit(self.d, "Mean x is 4 and sum x is 12. Mean x is 7.")
        self.assertEqual(a[-1]["dependencies"], [1])
        self.assertEqual(a[-1]["verdict"], C)

    def test_unsafe(self):
        for t in ['__import__("os") is 1', "Mean x is NaN", "Mean x where year>9 is 2"]:
            self.assertEqual(audit(self.d, t)[0]["verdict"], U)
        with self.assertRaises(ValueError):
            read("A,a\n1,2")

    def test_profile(self):
        self.assertEqual(profile(self.d)["rows"], 3)

    def test_method(self):
        self.assertEqual(
            [
                a["verdict"]
                for a in audit(
                    self.d, "sum x is 12 | chart: 1; costs causeS x; mean unknown is 5"
                )
            ],
            [C, S, S],
        )
