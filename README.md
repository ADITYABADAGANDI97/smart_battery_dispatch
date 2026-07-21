# Smart Battery Dispatch — AI-Driven Energy Trading Simulation

[![tests](https://github.com/adityabadagandi/smart_battery_dispatch/actions/workflows/tests.yml/badge.svg)](https://github.com/adityabadagandi/smart_battery_dispatch/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

A simulation study of **battery energy arbitrage on the German day-ahead electricity market**:
how much revenue can a small battery earn by charging when electricity is cheap and
discharging when it is expensive — and how close does a simple, realistic strategy get to the
theoretical optimum?

Built to explore how AI and optimization methods can support energy storage and trading,
in the spirit of AI-driven energy trading platforms (e.g., Terra One).

![Dispatch overview](assets/dispatch_overview.png)

## Research Question

Given hourly day-ahead prices for the DE-LU bidding zone, what is the optimal charge/discharge
schedule for a battery with finite capacity, power, and round-trip efficiency — and how large is
the **optimality gap** of a causal heuristic that cannot see future prices?

## Method

**Data.** Real day-ahead prices fetched from the public
[energy-charts.info](https://api.energy-charts.info) API (no key required), 15-minute resolution,
resampled to hourly means, and persisted to SQLite. A bundled sample week
(`data/sample_prices.csv`, a real API capture) makes the pipeline fully reproducible offline.

**System model.** 10 kWh battery, 5 kW charge/discharge power, 90 % round-trip efficiency
(split symmetrically, η = √0.9 ≈ 0.95 per direction). Hourly time steps. All parameters are
CLI-configurable.

**Strategies.**

| Strategy | Information | Role |
|---|---|---|
| Threshold (quartile) | Causal — past and present prices only | Realistic, implementable policy: charge in the cheapest quartile, discharge in the most expensive |
| Perfect foresight (DP) | Full price horizon | Exact optimum via dynamic programming over discretized state of charge — the **revenue upper bound** |

Negative prices (which occur in DE-LU) are handled naturally: the battery is *paid to charge*.

## Results (sample week, 06–13 July 2026, 192 hours)

| Metric | Threshold (causal) | Perfect foresight (upper bound) |
|---|---|---|
| Revenue | **+8.16 EUR** | **+11.53 EUR** |
| Energy charged | 73.79 kWh | 131.23 kWh |
| Energy discharged | 66.41 kWh | 118.11 kWh |
| Equivalent full cycles | 6.64 | 11.81 |

The causal threshold strategy captures **70.8 %** of the theoretical maximum revenue — an
optimality gap of ~29 %, which quantifies the value that better price forecasting could unlock.
Price range in the sample week: −10.71 to 213.31 EUR/MWh (mean 100.93).

**Key findings**

1. A trivially simple causal heuristic already captures the majority of available arbitrage
   value in a high-volatility week — but leaves a measurable, forecast-addressable gap.
2. The perfect-foresight DP provides a rigorous benchmark: strategy quality is *measured*,
   not assumed — the same evaluation discipline used in ML model selection.
3. Utilization differs substantially (6.6 vs. 11.8 cycles): the heuristic is conservative,
   which in practice also means less battery degradation per euro earned — a real trade-off
   any production system must price in.

## Limitations

- Day-ahead prices only; no intraday market, grid fees, or taxes, which materially reduce
  real-world arbitrage margins for small assets.
- No degradation cost model; cycling is treated as free.
- The threshold strategy uses the full-sample quartiles for threshold calibration — a
  production version would re-estimate them on a rolling window.

## Reproduction

```bash
pip install -r requirements.txt
python main.py              # live prices (falls back to bundled sample automatically)
python main.py --offline    # force the bundled sample week
python main.py --capacity 20 --power 10 --efficiency 0.92
python -m unittest discover tests   # 7 unit tests
```

Output: revenue/cycle summaries for both strategies, a SQLite record of prices and runs
(`data/battery.db`), and the chart above (`results/dispatch_overview.png`).

## Structure

```
smart_battery_dispatch/
├── main.py                  # CLI: fetch -> store -> simulate -> report
├── src/
│   ├── prices.py            # energy-charts API client, hourly resampling, offline fallback
│   ├── storage.py           # SQLite persistence (prices + simulation runs)
│   ├── battery.py           # battery model with physical constraints
│   ├── dispatch.py          # threshold heuristic + perfect-foresight DP
│   └── analysis.py          # revenue accounting, summaries, plotting
├── data/sample_prices.csv   # real DE-LU sample week (offline fallback)
├── tests/test_dispatch.py   # constraints, arbitrage, negative-price, benchmark tests
└── results/                 # generated charts (git-ignored)
```

## Author

Aditya Badagandi — M.Sc. Data Science, AI & Digital Business, Berlin;
AI Application Developer, Data Business GmbH

Related repositories:
[db-eddie-case-study](https://github.com/adityabadagandi/db-eddie-case-study) ·
[predictive-maintenance-neural-network](https://github.com/adityabadagandi/predictive-maintenance-neural-network) ·
[ledgar_legal_clause_classifier](https://github.com/adityabadagandi/ledgar_legal_clause_classifier)
