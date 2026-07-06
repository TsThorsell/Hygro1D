"""Core domain model for 1D hygrothermal calculations."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal


@dataclass(frozen=True)
class SorptionPoint:
    rh: float
    water_content_kg_m3: float


@dataclass(frozen=True)
class Material:
    name: str
    density_kg_m3: float
    heat_capacity_j_kgk: float
    conductivity_w_mk: float
    mu: float
    porosity_m3_m3: float = 0.0
    sorption: tuple[SorptionPoint, ...] = field(default_factory=tuple)

    def water_content(self, rh: float) -> float:
        points = sorted(self.sorption, key=lambda p: p.rh)
        if not points:
            return max(0.0, self.porosity_m3_m3 * 1000.0 * max(0.0, min(1.0, rh)))
        if rh <= points[0].rh:
            return points[0].water_content_kg_m3 * max(0.0, rh) / max(points[0].rh, 1e-9)
        for left, right in zip(points, points[1:]):
            if left.rh <= rh <= right.rh:
                span = max(right.rh - left.rh, 1e-9)
                f = (rh - left.rh) / span
                return left.water_content_kg_m3 + f * (right.water_content_kg_m3 - left.water_content_kg_m3)
        return points[-1].water_content_kg_m3

    def moisture_capacity_kg_m3rh(self, rh: float) -> float:
        points = sorted(self.sorption, key=lambda p: p.rh)
        if len(points) < 2:
            return max(1.0, self.porosity_m3_m3 * 1000.0)
        for left, right in zip(points, points[1:]):
            if left.rh <= rh <= right.rh:
                return max(1.0, (right.water_content_kg_m3 - left.water_content_kg_m3) / max(right.rh - left.rh, 1e-9))
        if rh < points[0].rh:
            return max(1.0, points[0].water_content_kg_m3 / max(points[0].rh, 1e-9))
        return max(1.0, (points[-1].water_content_kg_m3 - points[-2].water_content_kg_m3) / max(points[-1].rh - points[-2].rh, 1e-9))


@dataclass(frozen=True)
class Layer:
    name: str
    material: Material
    thickness_m: float
    cells: int = 3
    layer_type: Literal["solid", "ventilated_cavity"] = "solid"
    air_changes_per_hour: float = 0.0


@dataclass(frozen=True)
class Assembly:
    layers: tuple[Layer, ...]
    monitor_positions_m: tuple[float, ...] = field(default_factory=tuple)

    @property
    def thickness_m(self) -> float:
        return sum(layer.thickness_m for layer in self.layers)


@dataclass(frozen=True)
class SurfaceSettings:
    heat_transfer_w_m2k: float
    vapor_transfer_s_m: float = 0.0
    shortwave_absorptivity: float = 0.0
    longwave_emissivity: float = 0.9
    rain_absorption: float = 0.0
    explicit_radiation: bool = True


@dataclass(frozen=True)
class BoundaryConditions:
    exterior: SurfaceSettings
    interior: SurfaceSettings
    orientation_deg: float = 0.0
    inclination_deg: float = 90.0
    solar_reduction: float = 1.0
    sky_temperature_offset_k: float = -6.0


@dataclass(frozen=True)
class SimulationConfig:
    hours: int
    timestep_s: float = 3600.0
    initial_temp_c: float = 20.0
    initial_rh: float = 0.8
    max_rh: float = 1.0
    initial_mode: Literal["steady_glaser", "constant"] = "steady_glaser"
