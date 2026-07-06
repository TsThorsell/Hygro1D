"""Public transient calculation wrapper."""

from __future__ import annotations

from .climate import ClimateRecord
from .models import Assembly, BoundaryConditions, SimulationConfig
from .solver import SimulationResult, run_simulation


def calculate_transient(
    assembly: Assembly,
    exterior_climate: list[ClimateRecord],
    interior_climate: list[ClimateRecord],
    boundaries: BoundaryConditions,
    config: SimulationConfig,
) -> SimulationResult:
    result = run_simulation(assembly, exterior_climate, interior_climate, boundaries, config)
    if any(row.condensate_kg_m3 < -1e-12 for row in result.nodes):
        raise RuntimeError("transient solver produced negative condensate")
    return result
