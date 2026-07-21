"""Day-ahead electricity price ingestion.

Primary source: energy-charts.info public API (no key required),
bidding zone DE-LU, 15-minute resolution, resampled to hourly means.
Fallback: bundled sample CSV so the pipeline runs fully offline.
"""
from __future__ import annotations

import csv
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

API_URL = "https://api.energy-charts.info/price?bzn={zone}&start={start}&end={end}"
SAMPLE_CSV = Path(__file__).resolve().parent.parent / "data" / "sample_prices.csv"


def fetch_prices(zone: str = "DE-LU", start: str = "2026-07-06", end: str = "2026-07-13",
                 timeout: int = 20) -> list[dict]:
    """Fetch day-ahead prices and resample to hourly means.

    Returns a list of {"timestamp": ISO8601 str, "price_eur_mwh": float}.
    """
    url = API_URL.format(zone=zone, start=start, end=end)
    req = urllib.request.Request(url, headers={"User-Agent": "smart-battery-dispatch/1.0"})
    raw = json.load(urllib.request.urlopen(req, timeout=timeout))

    seconds, prices = raw["unix_seconds"], raw["price"]
    hourly: dict[str, list[float]] = {}
    for ts, p in zip(seconds, prices):
        if p is None:
            continue
        hour = datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%dT%H:00")
        hourly.setdefault(hour, []).append(float(p))

    return [
        {"timestamp": h, "price_eur_mwh": sum(v) / len(v)}
        for h, v in sorted(hourly.items())
    ]


def load_sample_prices(path: Path | None = None) -> list[dict]:
    """Load the bundled sample week (real DE-LU data, captured from the API)."""
    path = path or SAMPLE_CSV
    with open(path, newline="", encoding="utf-8") as f:
        return [
            {"timestamp": row["timestamp"], "price_eur_mwh": float(row["price_eur_mwh"])}
            for row in csv.DictReader(f)
        ]


def get_prices(offline: bool = False, **kwargs) -> tuple[list[dict], str]:
    """Return (prices, source_label). Falls back to sample data on any failure."""
    if not offline:
        try:
            return fetch_prices(**kwargs), "energy-charts.info API (live)"
        except Exception as exc:  # network down, API change, etc.
            print(f"[prices] live fetch failed ({exc}); using bundled sample data")
    return load_sample_prices(), "bundled sample (DE-LU, real API capture)"
