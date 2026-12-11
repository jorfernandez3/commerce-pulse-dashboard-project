"""Generate Commerce Pulse: reproducible SQL analytics and a portable HTML dashboard."""
import argparse
import csv
import itertools
import json
import random
import sqlite3
from contextlib import closing
from datetime import date, timedelta
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MARKETS = ("Germany", "Spain", "France", "Netherlands")
CATEGORIES = ("Electronics", "Home & Living", "Fashion", "Beauty")
CHANNELS = ("Retail Media", "Display")
START = date(2026, 6, 15)  # 24 complete Monday–Sunday weeks
DAYS = 168
SCHEMA = """
CREATE TABLE fact (
  day INTEGER NOT NULL, market TEXT NOT NULL, category TEXT NOT NULL, channel TEXT NOT NULL,
  sessions INTEGER NOT NULL, orders INTEGER NOT NULL, revenue INTEGER NOT NULL, spend INTEGER NOT NULL,
  PRIMARY KEY(day, market, category, channel)
);
"""
SELECT = """
SELECT {group}
       SUM(sessions) AS sessions, SUM(orders) AS orders,
       SUM(revenue) AS revenue, SUM(spend) AS spend
FROM fact
WHERE day >= ? AND day < ?
  AND (? = 'All' OR market = ?)
  AND (? = 'All' OR category = ?)
  AND (? = 'All' OR channel = ?)
{tail}
"""


def facts():
    rng = random.Random(2027)
    for day, mi, ci, ai in itertools.product(range(DAYS), range(4), range(4), range(2)):
        market, category, channel = MARKETS[mi], CATEGORIES[ci], CHANNELS[ai]
        traff = (1.42, 1.03, 1.16, 0.60)[mi] * (1.15, .95, 1.20, .84)[ci] * (1.25, .75)[ai]
        seasonal = (1 + (day // 7 % 6) * .018) * (1.12 if day % 7 >= 5 else 1)
        sessions = round(510 * traff * seasonal * rng.uniform(.86, 1.14))
        rate = (.044, .052, .047, .058)[ci] * (1.12, .84)[ai] * rng.uniform(.90, 1.10)
        aov = (151, 94, 72, 53)[ci] * rng.uniform(.90, 1.10)
        # Controlled scenario: no observed cause is encoded, only lower conversion.
        if day >= DAYS - 28 and (mi, ci, ai) == (0, 0, 0):
            rate *= .53
        if day >= DAYS - 28 and (mi, ci) == (1, 1):
            sessions = round(sessions * 1.22)
            rate *= 1.09
        orders = round(sessions * rate)
        yield day, market, category, channel, sessions, orders, round(orders * aov * 100), round(sessions * (.77, .39)[ai] * rng.uniform(.90, 1.12) * 100)


def database(rows=None):
    con = sqlite3.connect(":memory:")
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    con.executemany("INSERT INTO fact VALUES (?,?,?,?,?,?,?,?)", facts() if rows is None else rows)
    return con


def query(con, filters, start, end, grouping=""):
    groups = {"": ("", ""), "segment": ("market, category, channel, ", "GROUP BY market,category,channel"),
              "week": ("CAST(day / 7 AS INTEGER) AS week, ", "GROUP BY week ORDER BY week")}
    prefix, tail = groups[grouping]
    return [dict(row) for row in con.execute(SELECT.format(group=prefix, tail=tail),
            [start, end, *(value for value in filters for _ in range(2))])]


def ratio(numerator, denominator):
    return numerator / denominator if denominator else None


def kpis(row):
    sessions, orders, revenue, spend = (row[key] for key in ("sessions", "orders", "revenue", "spend"))
    return {"revenue": revenue / 100, "sessions": sessions, "orders": orders,
            "cvr": ratio(orders, sessions), "aov": ratio(revenue / 100, orders),
            "roas": ratio(revenue, spend)}


def bridge(current, prior):
    # Ordered bridge with one consistent sequence and no interaction residual:
    # traffic → conversion → order value. Attribution depends on the sequence.
    s0, s1 = prior["sessions"], current["sessions"]
    c0, c1 = prior["cvr"] or 0, current["cvr"] or 0
    a0, a1 = prior["aov"] or 0, current["aov"] or 0
    return [(s1-s0)*c0*a0, s1*(c1-c0)*a0, s1*c1*(a1-a0)]


def bounds(a, b):
    return [(START + timedelta(days=a)).isoformat(), (START + timedelta(days=b-1)).isoformat()]


def report(con, filters, weeks):
    start = DAYS - 7*weeks
    prior_start = start - 7*weeks
    current = kpis(query(con, filters, start, DAYS)[0])
    prior = kpis(query(con, filters, prior_start, start)[0])
    prev = {(r["market"], r["category"], r["channel"]): kpis(r)
            for r in query(con, filters, prior_start, start, "segment")}
    segments = []
    effects = [0.0, 0.0, 0.0]
    for row in query(con, filters, start, DAYS, "segment"):
        key = tuple(row[x] for x in ("market", "category", "channel"))
        now, before = kpis(row), prev[key]
        drivers = bridge(now, before)
        effects = [a + b for a, b in zip(effects, drivers)]
        segments.append({"key": key, "delta": round(now["revenue"]-before["revenue"], 2),
                         "now": now["revenue"], "previous": before["revenue"],
                         "cvr_now": now["cvr"], "cvr_previous": before["cvr"],
                         "traffic_now": now["sessions"], "traffic_prior": before["sessions"],
                         "drivers": [round(x, 2) for x in drivers]})
    segments.sort(key=lambda r: r["delta"])
    trend = [[(START + timedelta(weeks=r["week"])).isoformat(), r["revenue"]/100]
             for r in query(con, filters, 0, DAYS, "week")]
    return {"current":current, "prior":prior, "trend":trend,
            "segments":segments, "bridge":[round(x, 2) for x in effects],
            "current_dates":bounds(start,DAYS), "prior_dates":bounds(prior_start,start),
            "total_delta": round(current["revenue"] - prior["revenue"], 2)}


def build(destination=ROOT / "demo.html", data_path=ROOT / "data" / "commerce_daily.csv"):
    rows = list(facts())
    options = [["All", *MARKETS], ["All", *CATEGORIES], ["All", *CHANNELS]]
    with closing(database(rows)) as con:
        reports = {"|".join((*f, str(n))): report(con, f, n)
                   for f in itertools.product(*options) for n in (2, 4, 8)}
    payload = json.dumps({"options": options, "reports": reports}, separators=(",", ":"), ensure_ascii=False)
    template = (ROOT / "dashboard.html").read_text(encoding="utf-8")
    destination.write_text(template.replace("__PYTHON_REPORTS__", payload.replace("<", "\\u003c")), encoding="utf-8")
    data_path.parent.mkdir(exist_ok=True, parents=True)
    with data_path.open("w", newline="", encoding="utf-8") as file:
        out = csv.writer(file)
        out.writerow(["date","market","category","channel","sessions","orders","revenue_eur","spend_eur"])
        for day, m, c, a, sessions, orders, rev, spend in rows:
            out.writerow([(START+timedelta(days=day)).isoformat(), m,c,a,sessions,orders,f"{rev/100:.2f}",f"{spend/100:.2f}"])
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serve", action="store_true", help="Serve only the generated dashboard on localhost")
    parser.add_argument("--port", type=int, default=8501)
    args = parser.parse_args()
    output = build()
    if not args.serve:
        print(f"Generated {output.name}")
        return
    from tempfile import TemporaryDirectory
    from shutil import copy2
    with TemporaryDirectory() as public:
        copy2(output, Path(public) / "index.html")
        handler = partial(SimpleHTTPRequestHandler, directory=public)
        with ThreadingHTTPServer(("127.0.0.1", args.port), handler) as server:
            print(f"http://127.0.0.1:{args.port}", flush=True)
            server.serve_forever()


if __name__ == "__main__":
    main()
