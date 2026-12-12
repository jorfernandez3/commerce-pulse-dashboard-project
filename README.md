# Commerce Pulse
**Python + SQLite · Portfolio project · Synthetic retail-media data**

Commerce Pulse answers a commercial question: **Revenue declined. Which markets, categories or channels explain the change, and what should we investigate first?**

## Open the dashboard

- **Fastest:** open `demo.html` in Safari, Chrome or Firefox. It works offline and needs no installation. Filters and CSV export work in this version.
- **From source:** in the extracted folder, run `python3 pulse.py` (Python 3.10+). This recreates the demo and the CSV; no packages to install.
- **Local server (optional):** run `python3 pulse.py --serve` and open <http://127.0.0.1:8501>. Stop with Ctrl+C. Use `--port 8502` if needed.


## What the code does

- `pulse.py`: generates 5,376 daily aggregate records (24 weeks × 4 markets × 4 categories × 2 channels), queries them with parameterized SQLite SQL, calculates KPIs, builds the offline dashboard and optionally serves it locally.
- `dashboard.html`: lightweight UI template. JavaScript selects Python-calculated reports and draws the chart; the metric and bridge logic live in Python/SQL, not the browser.
- `demo.html`: generated, self-contained dashboard. No CDNs or APIs.
- `data/commerce_daily.csv`: reproducible synthetic inputs. Revenue and spend are stored in cents internally to keep aggregates exact. This demo uses only EUR.
- `test_pulse.py`: checks data integrity, the seeded scenario, metric math and report consistency. Run `python3 -m unittest -v`.

## Metric definitions and limits

- **Conversion:** total orders / total sessions. **AOV:** total sales revenue / total orders. **ROAS:** total simulated sales revenue / associated ad spend; it is not incremental ROAS or profit.
- For each segment, revenue is sessions × conversion × AOV. The bridge changes those three variables in that order while holding the others at their previous or updated values. The unrounded effects sum to the change; the displayed amounts are rounded. The allocation depends on the chosen order.
- Windows use complete weeks and compare equal numbers of days. This is a fixed synthetic portfolio scenario, not live monitoring and not Criteo or customer data. A real follow-up would validate tracking, attribution and product availability with the relevant teams.
