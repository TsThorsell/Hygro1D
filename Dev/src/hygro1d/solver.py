"""Simplified 1D transient heat and vapor solver."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path

from .climate import ClimateRecord, repeat_to_length
from .models import Assembly, BoundaryConditions, Layer, Material, SimulationConfig
from .psychrometrics import clamp_rh, relative_humidity, saturation_vapor_pressure_pa, vapor_pressure_pa
from .thermal import temperature_profile

SIGMA = 5.670374419e-8
DELTA_AIR = 2.0e-10
WATER_DENSITY = 1000.0


@dataclass(frozen=True)
class NodeResult:
    hour: int
    x_m: float
    layer: str
    temp_c: float
    rh: float
    vapor_pressure_pa: float
    water_content_kg_m3: float
    condensate_kg_m3: float


@dataclass(frozen=True)
class LayerResult:
    hour: int
    layer: str
    mean_temp_c: float
    mean_rh: float
    water_content_kg_m2: float
    condensate_kg_m2: float


@dataclass(frozen=True)
class SimulationResult:
    nodes: list[NodeResult]
    layers: list[LayerResult]
    warnings: tuple[str, ...]

    def write_csv(self, prefix: str | Path) -> None:
        prefix = Path(prefix)
        prefix.parent.mkdir(parents=True, exist_ok=True)
        _write_csv(prefix.with_name(prefix.name + "_nodes.csv"), self.nodes)
        _write_csv(prefix.with_name(prefix.name + "_layers.csv"), self.layers)
        prefix.with_name(prefix.name + "_summary.json").write_text(
            json.dumps({"warnings": list(self.warnings), "node_rows": len(self.nodes), "layer_rows": len(self.layers)}, indent=2),
            encoding="utf-8",
        )

    def write_parquet(self, prefix: str | Path) -> None:
        try:
            import pandas as pd  # type: ignore
        except ImportError as exc:
            raise RuntimeError("Parquet export requires optional dependencies: pandas and pyarrow") from exc
        prefix = Path(prefix)
        prefix.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame([row.__dict__ for row in self.nodes]).to_parquet(prefix.with_name(prefix.name + "_nodes.parquet"))
        pd.DataFrame([row.__dict__ for row in self.layers]).to_parquet(prefix.with_name(prefix.name + "_layers.parquet"))


@dataclass
class _Cell:
    layer: Layer
    material: Material
    dx: float
    x: float


def run_simulation(
    assembly: Assembly,
    exterior_climate: list[ClimateRecord],
    interior_climate: list[ClimateRecord],
    boundaries: BoundaryConditions,
    config: SimulationConfig,
) -> SimulationResult:
    cells = _build_cells(assembly)
    exterior = repeat_to_length(exterior_climate, config.hours)
    interior = repeat_to_length(interior_climate, config.hours)
    temps, vapor, condensate = _initial_state(assembly, cells, exterior[0], interior[0], boundaries, config)
    nodes: list[NodeResult] = []
    layers: list[LayerResult] = []
    warnings = ["MVP: ingen generell kapillar vattentransport; resultat ska valideras mot WUFI/matdata."]

    nodes.extend(_node_results(0, cells, temps, vapor, condensate))
    layers.extend(_layer_results(0, cells, temps, vapor, condensate))

    for hour in range(1, config.hours + 1):
        out = exterior[hour - 1]
        inn = interior[hour - 1]
        temps = _solve_heat(cells, temps, out, inn, boundaries, config.timestep_s)
        vapor, condensate = _solve_vapor(cells, temps, vapor, condensate, out, inn, boundaries, config.timestep_s, config.max_rh)
        nodes.extend(_node_results(hour, cells, temps, vapor, condensate))
        layers.extend(_layer_results(hour, cells, temps, vapor, condensate))
    return SimulationResult(nodes, layers, tuple(warnings))


def _initial_state(
    assembly: Assembly,
    cells: list[_Cell],
    out: ClimateRecord,
    inn: ClimateRecord,
    boundaries: BoundaryConditions,
    config: SimulationConfig,
) -> tuple[list[float], list[float], list[float]]:
    if config.initial_mode == "constant":
        return (
            [config.initial_temp_c for _ in cells],
            [vapor_pressure_pa(config.initial_temp_c, config.initial_rh) for _ in cells],
            [0.0 for _ in cells],
        )
    if config.initial_mode != "steady_glaser":
        raise ValueError(f"unsupported initial_mode: {config.initial_mode}")

    temp_interfaces = temperature_profile(
        assembly,
        indoor_temp_c=inn.temp_c,
        outdoor_temp_c=out.temp_c,
        rsi_m2k_w=1.0 / max(boundaries.interior.heat_transfer_w_m2k, 1e-9),
        rse_m2k_w=1.0 / max(boundaries.exterior.heat_transfer_w_m2k, 1e-9),
    )
    vapor_interfaces = steady_glaser(assembly, out.temp_c, out.rh, inn.temp_c, inn.rh)
    temps = [_interp_profile(cell.x, [(row.x_m, row.temperature_c) for row in temp_interfaces]) for cell in cells]
    vapor = [_interp_profile(cell.x, [(row["x_m"], row["vapor_pressure_pa"]) for row in vapor_interfaces]) for cell in cells]
    condensate = [0.0 for _ in cells]
    for i, pressure in enumerate(vapor):
        p_sat = saturation_vapor_pressure_pa(temps[i])
        if pressure > p_sat:
            condensate[i] = (pressure - p_sat) * cell_air_storage(cells[i], temps[i])
            vapor[i] = p_sat
    return temps, vapor, condensate


def _interp_profile(x: float, profile: list[tuple[float, float]]) -> float:
    if x <= profile[0][0]:
        return profile[0][1]
    for (x0, y0), (x1, y1) in zip(profile, profile[1:]):
        if x0 <= x <= x1:
            f = (x - x0) / max(x1 - x0, 1e-12)
            return y0 + f * (y1 - y0)
    return profile[-1][1]


def steady_glaser(assembly: Assembly, temp_left_c: float, rh_left: float, temp_right_c: float, rh_right: float) -> list[dict[str, float]]:
    """Classical stationary vapor-pressure profile at layer interfaces.

    The left side is exterior/cold side in the current UI orientation.
    """
    total_r = sum(layer.thickness_m * layer.material.mu for layer in assembly.layers)
    p_left = vapor_pressure_pa(temp_left_c, rh_left)
    p_right = vapor_pressure_pa(temp_right_c, rh_right)
    x = 0.0
    r = 0.0
    profile = [{"x_m": 0.0, "vapor_pressure_pa": p_left}]
    for layer in assembly.layers:
        x += layer.thickness_m
        r += layer.thickness_m * layer.material.mu
        p = p_left + (p_right - p_left) * r / max(total_r, 1e-9)
        profile.append({"x_m": x, "vapor_pressure_pa": p})
    return profile


def _build_cells(assembly: Assembly) -> list[_Cell]:
    cells: list[_Cell] = []
    x = 0.0
    for layer in assembly.layers:
        count = max(1, layer.cells)
        dx = layer.thickness_m / count
        for _ in range(count):
            cells.append(_Cell(layer=layer, material=layer.material, dx=dx, x=x + dx / 2.0))
            x += dx
    return cells


def _solve_heat(cells: list[_Cell], previous: list[float], out: ClimateRecord, inn: ClimateRecord, bc: BoundaryConditions, dt: float) -> list[float]:
    n = len(cells)
    a = [0.0] * n
    b = [0.0] * n
    c = [0.0] * n
    d = [0.0] * n
    q_solar = bc.exterior.shortwave_absorptivity * bc.solar_reduction * out.solar_w_m2
    sky_c = out.temp_c + bc.sky_temperature_offset_k
    surface_k = previous[0] + 273.15
    sky_k = sky_c + 273.15
    q_long = 0.0
    if bc.exterior.explicit_radiation:
        q_long = bc.exterior.longwave_emissivity * SIGMA * (sky_k**4 - surface_k**4)
    exterior_eq = out.temp_c + (q_solar + q_long) / max(bc.exterior.heat_transfer_w_m2k, 1e-9)

    for i, cell in enumerate(cells):
        cap = cell.material.density_kg_m3 * cell.material.heat_capacity_j_kgk * cell.dx / dt
        left_g = _heat_conductance(cells[i - 1], cell) if i else bc.exterior.heat_transfer_w_m2k
        right_g = _heat_conductance(cell, cells[i + 1]) if i < n - 1 else bc.interior.heat_transfer_w_m2k
        a[i] = -left_g if i else 0.0
        c[i] = -right_g if i < n - 1 else 0.0
        b[i] = cap + left_g + right_g
        d[i] = cap * previous[i]
        if i == 0:
            d[i] += left_g * exterior_eq
        if i == n - 1:
            d[i] += right_g * inn.temp_c
        if cell.layer.layer_type == "ventilated_cavity" and cell.layer.air_changes_per_hour > 0.0:
            g_air = cell.layer.air_changes_per_hour / 3600.0 * 1200.0 * cell.dx
            b[i] += g_air
            d[i] += g_air * out.temp_c
    return _solve_tridiagonal(a, b, c, d)


def _solve_vapor(
    cells: list[_Cell],
    temps: list[float],
    previous: list[float],
    previous_condensate: list[float],
    out: ClimateRecord,
    inn: ClimateRecord,
    bc: BoundaryConditions,
    dt: float,
    max_rh: float,
) -> tuple[list[float], list[float]]:
    n = len(cells)
    a = [0.0] * n
    b = [0.0] * n
    c = [0.0] * n
    d = [0.0] * n
    p_out = vapor_pressure_pa(out.temp_c, out.rh)
    p_in = vapor_pressure_pa(inn.temp_c, inn.rh)
    for i, cell in enumerate(cells):
        rh_prev = clamp_rh(relative_humidity(temps[i], previous[i]))
        cap = cell.material.moisture_capacity_kg_m3rh(rh_prev) / max(saturation_vapor_pressure_pa(temps[i]), 1.0) * cell.dx / dt
        left_g = _vapor_conductance(cells[i - 1], cell) if i else _surface_vapor_conductance(bc.exterior.vapor_transfer_s_m)
        right_g = _vapor_conductance(cell, cells[i + 1]) if i < n - 1 else _surface_vapor_conductance(bc.interior.vapor_transfer_s_m)
        a[i] = -left_g if i else 0.0
        c[i] = -right_g if i < n - 1 else 0.0
        b[i] = cap + left_g + right_g
        d[i] = cap * previous[i]
        if i == 0:
            d[i] += left_g * p_out
        if i == n - 1:
            d[i] += right_g * p_in
        if cell.layer.layer_type == "ventilated_cavity" and cell.layer.air_changes_per_hour > 0.0:
            g_air = cell.layer.air_changes_per_hour / 3600.0 * cell.dx / max(R_vapor_resistance_air(), 1e-12)
            b[i] += g_air
            d[i] += g_air * p_out
    solved = _solve_tridiagonal(a, b, c, d)
    condensate = list(previous_condensate)
    for i, p in enumerate(solved):
        p_sat = saturation_vapor_pressure_pa(temps[i]) * max_rh
        if p > p_sat:
            excess = (p - p_sat) * cell_air_storage(cells[i], temps[i])
            condensate[i] += max(0.0, excess)
            solved[i] = p_sat
        elif condensate[i] > 0.0 and p < p_sat:
            deficit = (p_sat - p) * cell_air_storage(cells[i], temps[i])
            release = min(condensate[i], deficit)
            condensate[i] -= release
            solved[i] = min(p_sat, p + release / max(cell_air_storage(cells[i], temps[i]), 1e-12))
    return solved, condensate


def _heat_conductance(left: _Cell, right: _Cell) -> float:
    resistance = left.dx / (2.0 * left.material.conductivity_w_mk) + right.dx / (2.0 * right.material.conductivity_w_mk)
    return 1.0 / max(resistance, 1e-12)


def _vapor_conductance(left: _Cell, right: _Cell) -> float:
    resistance = left.dx * left.material.mu / (2.0 * DELTA_AIR) + right.dx * right.material.mu / (2.0 * DELTA_AIR)
    return 1.0 / max(resistance, 1e-12)


def _surface_vapor_conductance(extra_sd_m: float) -> float:
    return DELTA_AIR / max(extra_sd_m + 0.01, 0.01)


def _solve_tridiagonal(a: list[float], b: list[float], c: list[float], d: list[float]) -> list[float]:
    n = len(d)
    cp = [0.0] * n
    dp = [0.0] * n
    cp[0] = c[0] / b[0]
    dp[0] = d[0] / b[0]
    for i in range(1, n):
        denom = b[i] - a[i] * cp[i - 1]
        cp[i] = c[i] / denom if i < n - 1 else 0.0
        dp[i] = (d[i] - a[i] * dp[i - 1]) / denom
    x = [0.0] * n
    x[-1] = dp[-1]
    for i in range(n - 2, -1, -1):
        x[i] = dp[i] - cp[i] * x[i + 1]
    return x


def _node_results(hour: int, cells: list[_Cell], temps: list[float], vapor: list[float], condensate: list[float]) -> list[NodeResult]:
    return [
        NodeResult(
            hour,
            cell.x,
            cell.layer.name,
            temps[i],
            relative_humidity(temps[i], vapor[i]),
            vapor[i],
            cell.material.water_content(clamp_rh(relative_humidity(temps[i], vapor[i]))) + condensate[i],
            condensate[i],
        )
        for i, cell in enumerate(cells)
    ]


def _layer_results(hour: int, cells: list[_Cell], temps: list[float], vapor: list[float], condensate: list[float]) -> list[LayerResult]:
    rows: list[LayerResult] = []
    names = []
    for cell in cells:
        if cell.layer.name not in names:
            names.append(cell.layer.name)
    for name in names:
        idx = [i for i, cell in enumerate(cells) if cell.layer.name == name]
        mean_temp = sum(temps[i] for i in idx) / len(idx)
        mean_rh = sum(relative_humidity(temps[i], vapor[i]) for i in idx) / len(idx)
        water = sum(cells[i].material.water_content(clamp_rh(relative_humidity(temps[i], vapor[i]))) * cells[i].dx for i in idx)
        cond = sum(condensate[i] * cells[i].dx for i in idx)
        rows.append(LayerResult(hour, name, mean_temp, mean_rh, water, cond))
    return rows


def _write_csv(path: Path, rows: list[object]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    keys = list(rows[0].__dict__.keys())
    lines = [",".join(keys)]
    for row in rows:
        lines.append(",".join(str(row.__dict__[key]) for key in keys))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def R_vapor_resistance_air() -> float:
    return 1.0 / DELTA_AIR


def cell_air_storage(cell: _Cell, temp_c: float) -> float:
    return cell.dx / (461.5 * (temp_c + 273.15))
