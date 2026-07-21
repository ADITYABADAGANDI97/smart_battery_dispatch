"""Battery model for the dispatch simulation.

All energies in kWh, powers in kW, time steps are one hour.
Round-trip efficiency is split symmetrically between charge and discharge.
"""
from dataclasses import dataclass
import math


@dataclass
class Battery:
    capacity_kwh: float = 10.0
    power_kw: float = 5.0
    roundtrip_efficiency: float = 0.90
    soc_kwh: float = 0.0  # state of charge at t=0

    def __post_init__(self):
        # sqrt split: charge_eff * discharge_eff = roundtrip_efficiency
        self.eta = math.sqrt(self.roundtrip_efficiency)
        if not 0.0 <= self.soc_kwh <= self.capacity_kwh:
            raise ValueError("initial SoC outside [0, capacity]")

    def max_charge_in(self) -> float:
        """Energy that can be drawn from the grid for charging this hour (kWh)."""
        room = (self.capacity_kwh - self.soc_kwh) / self.eta
        return max(0.0, min(self.power_kw, room))

    def max_discharge_out(self) -> float:
        """Energy that can be delivered to the grid this hour (kWh)."""
        available = self.soc_kwh * self.eta
        return max(0.0, min(self.power_kw, available))

    def charge(self, grid_kwh: float) -> None:
        if grid_kwh < 0 or grid_kwh > self.max_charge_in() + 1e-9:
            raise ValueError(f"invalid charge {grid_kwh}")
        self.soc_kwh += grid_kwh * self.eta

    def discharge(self, grid_kwh: float) -> None:
        if grid_kwh < 0 or grid_kwh > self.max_discharge_out() + 1e-9:
            raise ValueError(f"invalid discharge {grid_kwh}")
        self.soc_kwh -= grid_kwh / self.eta
