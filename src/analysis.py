"""Result accounting, summary statistics, and visualization."""
from __future__ import annotations

from pathlib import Path

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"


def summarize(strategy: str, log: list[dict], revenue: float) -> dict:
    charged = sum(r["charge_kwh"] for r in log)
    discharged = sum(r["discharge_kwh"] for r in log)
    prices = [r["price_eur_mwh"] for r in log]
    return {
        "strategy": strategy,
        "n_hours": len(log),
        "revenue_eur": round(revenue, 2),
        "charged_kwh": round(charged, 2),
        "discharged_kwh": round(discharged, 2),
        "cycles": round(discharged / (max(r["soc_kwh"] for r in log) or 1) if discharged else 0, 2),
        "price_min_eur_mwh": round(min(prices), 2),
        "price_max_eur_mwh": round(max(prices), 2),
        "price_mean_eur_mwh": round(sum(prices) / len(prices), 2),
    }


def print_summary(s: dict) -> None:
    print(f"\n=== {s['strategy']} ===")
    print(f"  horizon:            {s['n_hours']} hours")
    print(f"  revenue:            {s['revenue_eur']:+.2f} EUR")
    print(f"  energy charged:     {s['charged_kwh']:.2f} kWh")
    print(f"  energy discharged:  {s['discharged_kwh']:.2f} kWh")
    print(f"  equivalent cycles:  {s['cycles']:.2f}")
    print(f"  price min/mean/max: {s['price_min_eur_mwh']} / "
          f"{s['price_mean_eur_mwh']} / {s['price_max_eur_mwh']} EUR/MWh")


def plot_results(price_log: list[dict], pf_log: list[dict], out: Path | None = None) -> Path:
    """Save price curve + state-of-charge trajectories as PNG."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    out = out or RESULTS_DIR / "dispatch_overview.png"
    out.parent.mkdir(parents=True, exist_ok=True)

    hours = range(len(price_log))
    prices = [r["price_eur_mwh"] for r in price_log]
    soc_threshold = [r["soc_kwh"] for r in price_log]
    soc_pf = [r["soc_kwh"] for r in pf_log]

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 6), sharex=True)
    ax1.plot(hours, prices, color="#0f4c81", lw=1.2)
    ax1.set_ylabel("Day-ahead price (EUR/MWh)")
    ax1.axhline(0, color="grey", lw=0.6, ls="--")
    ax1.set_title("DE-LU day-ahead prices and battery state of charge")
    ax1.grid(alpha=0.3)

    ax2.plot(hours, soc_threshold, label="Threshold strategy", color="#e67e22", lw=1.2)
    ax2.plot(hours, soc_pf, label="Perfect foresight (upper bound)", color="#1b6e4b", lw=1.2)
    ax2.set_ylabel("State of charge (kWh)")
    ax2.set_xlabel("Hour")
    ax2.legend()
    ax2.grid(alpha=0.3)

    fig.tight_layout()
    fig.savefig(out, dpi=120)
    return out
