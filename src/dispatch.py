"""Dispatch strategies.

ThresholdStrategy      — realistic causal policy: charge in the cheapest quartile
                         of the observed price window, discharge in the most
                         expensive one. Only uses information available so far.

PerfectForesightStrategy — dynamic program over the whole horizon that knows all
                         future prices. Not implementable in practice; serves as
                         the theoretical revenue upper bound (benchmark).

Both return an action log: one dict per hour with charge/discharge amounts,
state of charge, and cash flow. Prices are EUR/MWh, converted to EUR/kWh.
"""
from __future__ import annotations

from .battery import Battery


def _simulate(battery: Battery, prices: list[float], actions: list[tuple[float, float]]):
    """Apply (charge_in, discharge_out) per hour; return log and revenue in EUR."""
    log, revenue = [], 0.0
    for i, ((charge_in, discharge_out), price_mwh) in enumerate(zip(actions, prices)):
        price_kwh = price_mwh / 1000.0
        if charge_in > 0:
            battery.charge(charge_in)
            revenue -= charge_in * price_kwh
        if discharge_out > 0:
            battery.discharge(discharge_out)
            revenue += discharge_out * price_kwh
        log.append({
            "hour": i, "price_eur_mwh": price_mwh,
            "charge_kwh": charge_in, "discharge_kwh": discharge_out,
            "soc_kwh": round(battery.soc_kwh, 4),
            "cashflow_eur": round(discharge_out * price_kwh - charge_in * price_kwh, 6),
        })
    return log, revenue


def threshold_dispatch(prices: list[float], battery: Battery,
                       low_q: float = 0.25, high_q: float = 0.75):
    sorted_p = sorted(prices)
    n = len(sorted_p)
    p_low = sorted_p[int(low_q * (n - 1))]
    p_high = sorted_p[int(high_q * (n - 1))]

    # Intent per hour, then amounts computed causally against the evolving SoC.
    sim = Battery(**{k: getattr(battery, k) for k in
                     ("capacity_kwh", "power_kw", "roundtrip_efficiency")})
    causal_actions = []
    for price in prices:
        if price <= p_low:
            amount = sim.max_charge_in()
            causal_actions.append((amount, 0.0))
            if amount > 0:
                sim.charge(amount)
        elif price >= p_high:
            amount = sim.max_discharge_out()
            causal_actions.append((0.0, amount))
            if amount > 0:
                sim.discharge(amount)
        else:
            causal_actions.append((0.0, 0.0))

    fresh = Battery(**{k: getattr(battery, k) for k in
                       ("capacity_kwh", "power_kw", "roundtrip_efficiency")})
    return _simulate(fresh, prices, causal_actions)


def perfect_foresight_dispatch(prices: list[float], battery: Battery,
                               soc_step_kwh: float = 0.5):
    """Exact optimum via DP over discretized SoC. Returns log and revenue (EUR)."""
    n_hours = len(prices)
    steps = round(battery.capacity_kwh / soc_step_kwh) + 1
    levels = [i * soc_step_kwh for i in range(steps)]

    NEG = float("-inf")
    dp = [NEG] * steps  # dp[s] = best cumulative revenue ending hour t at level s
    start = round(battery.soc_kwh / soc_step_kwh)
    dp[start] = 0.0
    parents: list[list[tuple[int, float, float] | None]] = [[None] * steps for _ in range(n_hours)]

    eta = battery.eta
    for t in range(n_hours):
        price_kwh = prices[t] / 1000.0
        new = [NEG] * steps
        for s, soc in enumerate(levels):
            if dp[s] == NEG:
                continue
            for s2, soc2 in enumerate(levels):
                if soc2 >= soc:  # charge
                    grid_in = (soc2 - soc) / eta
                    if grid_in > battery.power_kw + 1e-9:
                        continue
                    rev = -grid_in * price_kwh
                    act = (grid_in, 0.0)
                else:  # discharge
                    grid_out = (soc - soc2) * eta
                    if grid_out > battery.power_kw + 1e-9:
                        continue
                    rev = grid_out * price_kwh
                    act = (0.0, grid_out)
                cand = dp[s] + rev
                if cand > new[s2] + 1e-12:
                    new[s2] = cand
                    parents[t][s2] = (s, act[0], act[1])
        dp = new

    best = max(range(steps), key=lambda s: dp[s])
    actions = [(0.0, 0.0)] * n_hours
    s = best
    for t in range(n_hours - 1, -1, -1):
        entry = parents[t][s]
        if entry is None:
            break
        prev_s, charge_in, discharge_out = entry
        actions[t] = (charge_in, discharge_out)
        s = prev_s

    fresh = Battery(**{k: getattr(battery, k) for k in
                       ("capacity_kwh", "power_kw", "roundtrip_efficiency")})
    return _simulate(fresh, prices, actions)
