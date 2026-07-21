"""CLI entry point: fetch -> store -> simulate -> report.

Usage:
    python main.py                 # live prices (falls back to bundled sample)
    python main.py --offline       # force bundled sample week
    python main.py --capacity 10 --power 5 --efficiency 0.9
"""
from __future__ import annotations

import argparse

from src.analysis import plot_results, print_summary, summarize
from src.battery import Battery
from src.dispatch import perfect_foresight_dispatch, threshold_dispatch
from src.prices import get_prices
from src.storage import load_prices, store_prices, store_run


def main() -> None:
    parser = argparse.ArgumentParser(description="Smart battery dispatch simulation")
    parser.add_argument("--offline", action="store_true", help="use bundled sample data")
    parser.add_argument("--capacity", type=float, default=10.0, help="battery capacity (kWh)")
    parser.add_argument("--power", type=float, default=5.0, help="max charge/discharge power (kW)")
    parser.add_argument("--efficiency", type=float, default=0.90, help="round-trip efficiency")
    args = parser.parse_args()

    prices, source = get_prices(offline=args.offline)
    print(f"[main] {len(prices)} hourly prices from: {source}")
    store_prices(prices, source)
    print(f"[main] stored {len(load_prices())} rows in SQLite (data/battery.db)")

    series = [p["price_eur_mwh"] for p in prices]
    battery = Battery(capacity_kwh=args.capacity, power_kw=args.power,
                      roundtrip_efficiency=args.efficiency)
    print(f"[main] battery: {battery.capacity_kwh} kWh, {battery.power_kw} kW, "
          f"eta_rt={battery.roundtrip_efficiency}")

    th_log, th_rev = threshold_dispatch(series, battery)
    pf_log, pf_rev = perfect_foresight_dispatch(series, battery)

    th = summarize("Threshold (causal heuristic)", th_log, th_rev)
    pf = summarize("Perfect foresight (DP upper bound)", pf_log, pf_rev)
    print_summary(th)
    print_summary(pf)
    store_run(th)
    store_run(pf)

    if pf["revenue_eur"] > 0:
        gap = 100 * (1 - th["revenue_eur"] / pf["revenue_eur"])
        print(f"\n[main] threshold strategy captures {100 - gap:.1f}% of the theoretical "
              f"maximum revenue (optimality gap {gap:.1f}%)")

    out = plot_results(th_log, pf_log)
    print(f"[main] chart saved to {out}")


if __name__ == "__main__":
    main()
