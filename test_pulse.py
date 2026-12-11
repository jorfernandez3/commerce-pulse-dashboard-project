import itertools
import unittest
from contextlib import closing

from pulse import CHANNELS, CATEGORIES, DAYS, MARKETS, bridge, database, facts, report


class CommercePulseTests(unittest.TestCase):
    def test_seed_and_row_integrity(self):
        rows = list(facts())
        self.assertEqual(len(rows), DAYS * 4 * 4 * 2)
        self.assertEqual(rows, list(facts()))
        self.assertEqual(len({r[:4] for r in rows}), len(rows))
        self.assertTrue(all(0 <= r[5] <= r[4] and r[6] >= 0 and r[7] > 0 for r in rows))

    def test_all_filter_and_window_combinations(self):
        with closing(database()) as con:
            for market, category, channel, weeks in itertools.product(
                ("All", *MARKETS), ("All", *CATEGORIES), ("All", *CHANNELS), (2, 4, 8)
            ):
                with self.subTest(filters=(market, category, channel), weeks=weeks):
                    r = report(con, (market, category, channel), weeks)
                    self.assertAlmostEqual(sum(s["delta"] for s in r["segments"]), r["total_delta"], places=2)
                    self.assertAlmostEqual(sum(r["bridge"]), r["total_delta"], delta=.02)
                    self.assertAlmostEqual(r["current"]["cvr"], r["current"]["orders"]/r["current"]["sessions"])
                    self.assertEqual(len(r["trend"]), 24)
                    self.assertTrue(all(a <= b for a,b in zip([s["delta"] for s in r["segments"]], [s["delta"] for s in r["segments"]][1:])))
                    for s in r["segments"]:
                        for actual, expected in zip(s["key"], (market,category,channel)):
                            self.assertTrue(expected == "All" or actual == expected)

    def test_default_story_and_drilldown(self):
        with closing(database()) as con:
            r = report(con, ("All","All","All"), 4)
            self.assertLess(r["total_delta"], 0)
            self.assertGreater(r["current"]["sessions"], r["prior"]["sessions"])
            top = r["segments"][0]
            self.assertEqual(top["key"], ("Germany","Electronics","Retail Media"))
            self.assertAlmostEqual(top["delta"], -120305.12)
            self.assertTrue(top["drivers"][1] < top["drivers"][0] < 0)
            drill = report(con, top["key"], 4)
            self.assertAlmostEqual(drill["total_delta"], top["delta"])
            self.assertEqual(len(drill["segments"]), 1)

    def test_bridge_has_no_residual(self):
        prior = {"sessions": 100, "cvr": .1, "aov": 30}
        current = {"sessions": 150, "cvr": .08, "aov": 40}
        self.assertEqual(sum(bridge(current, prior)), 180)


if __name__ == "__main__":
    unittest.main()
