"""SQLite persistence for price series and simulation results."""
from __future__ import annotations

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "battery.db"


def _connect(db_path: Path | None = None) -> sqlite3.Connection:
    path = db_path or DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(path)


def store_prices(prices: list[dict], source: str, db_path: Path | None = None) -> int:
    """Upsert hourly prices. Returns number of rows written."""
    with _connect(db_path) as con:
        con.execute(
            "CREATE TABLE IF NOT EXISTS prices ("
            "timestamp TEXT PRIMARY KEY, price_eur_mwh REAL NOT NULL, source TEXT NOT NULL)"
        )
        con.executemany(
            "INSERT OR REPLACE INTO prices VALUES (?, ?, ?)",
            [(p["timestamp"], p["price_eur_mwh"], source) for p in prices],
        )
        return con.total_changes


def load_prices(db_path: Path | None = None) -> list[dict]:
    with _connect(db_path) as con:
        con.execute(
            "CREATE TABLE IF NOT EXISTS prices ("
            "timestamp TEXT PRIMARY KEY, price_eur_mwh REAL NOT NULL, source TEXT NOT NULL)"
        )
        rows = con.execute(
            "SELECT timestamp, price_eur_mwh FROM prices ORDER BY timestamp"
        ).fetchall()
    return [{"timestamp": t, "price_eur_mwh": p} for t, p in rows]


def store_run(summary: dict, db_path: Path | None = None) -> None:
    """Persist one simulation summary for run-to-run comparison."""
    with _connect(db_path) as con:
        con.execute(
            "CREATE TABLE IF NOT EXISTS runs ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, strategy TEXT, revenue_eur REAL, "
            "charged_kwh REAL, discharged_kwh REAL, cycles REAL, n_hours INTEGER, "
            "run_at TEXT DEFAULT CURRENT_TIMESTAMP)"
        )
        con.execute(
            "INSERT INTO runs (strategy, revenue_eur, charged_kwh, discharged_kwh, cycles, n_hours)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (summary["strategy"], summary["revenue_eur"], summary["charged_kwh"],
             summary["discharged_kwh"], summary["cycles"], summary["n_hours"]),
        )
