# Commerce Pulse
**Python + SQLite · Portfolio project · Synthetic retail-media data**

Commerce Pulse answers a commercial question: **Revenue declined. Which markets, categories or channels explain the change, and what should we investigate first?**

## Open the dashboard

- **Fastest:** open `demo.html` in Safari, Chrome or Firefox. It works offline and needs no installation. Filters and CSV export work in this version.
- **From source:** in the extracted folder, run `python3 pulse.py` (Python 3.10+). This recreates the demo and the CSV; no packages to install.
- **Local server (optional):** run `python3 pulse.py --serve` and open <http://127.0.0.1:8501>. Stop with Ctrl+C. Use `--port 8502` if needed.

## Demo en 90 segundos

1. Abre la vista general: las últimas 4 semanas bajan **€65.029 (-2,6%)**, aunque las sesiones aumentan **2,3%**. La conversión pasa de **5,05% a 4,92%**.
2. Pulsa **Drill into this segment**. **Germany → Electronics → Retail Media** pierde **€120.305** y su conversión cae de **4,97% a 2,62%**. Esa pérdida es mayor que la caída agregada porque otros segmentos compensan parte del descenso.
3. Explica la decisión: revisar disponibilidad, mezcla de productos y conversión por dispositivo o página de destino antes de tocar el presupuesto. El dashboard **localiza** el problema; no demuestra la causa.
4. Si te preguntan por reproducibilidad, cambia el período a 2 u 8 semanas y descarga el CSV del segmento. El CSV incluye los dos períodos y los efectos del puente de ingresos.

### A short pitch in English

> Commerce Pulse helps a commercial team explain why revenue changed. I start with the overall trend, then drill down by market, category and channel. In this simulated case, revenue fell even though traffic increased. The biggest loss was in German electronics retail media, where conversion declined. That tells me where to investigate next, not what caused the drop.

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
