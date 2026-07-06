"""Stationary Glaser calculations."""

from __future__ import annotations

from dataclasses import dataclass

from .models import Assembly
from .psychrometrics import relative_humidity, saturation_vapor_pressure_pa, vapor_pressure_pa
from .thermal import temperature_profile


@dataclass(frozen=True)
class GlaserInterface:
    index: int
    x_m: float
    temperature_c: float
    vapor_pressure_pa: float
    saturation_pressure_pa: float
    relative_humidity: float
    margin_pa: float
    condensation_risk: bool
    sd_running_m: float


@dataclass(frozen=True)
class GlaserResult:
    interfaces: tuple[GlaserInterface, ...]
    condensation_risk: bool
    max_relative_humidity: float
    warnings: tuple[str, ...]


def calculate_glaser(
    assembly: Assembly,
    indoor_temp_c: float,
    indoor_rh: float,
    outdoor_temp_c: float,
    outdoor_rh: float,
    rsi_m2k_w: float = 0.13,
    rse_m2k_w: float = 0.04,
    sd_inside_m: float = 0.0,
    sd_outside_m: float = 0.0,
) -> GlaserResult:
    p_in = vapor_pressure_pa(indoor_temp_c, indoor_rh)
    p_out = vapor_pressure_pa(outdoor_temp_c, outdoor_rh)
    total_sd = sd_inside_m + sum(layer.thickness_m * layer.material.mu for layer in assembly.layers) + sd_outside_m
    if total_sd <= 0:
        raise ValueError("total sd resistance must be positive")
    temps = temperature_profile(assembly, indoor_temp_c, outdoor_temp_c, rsi_m2k_w, rse_m2k_w)
    rows: list[GlaserInterface] = []
    running_sd = sd_outside_m
    for idx, thermal_row in enumerate(temps):
        if idx > 0:
            layer = assembly.layers[idx - 1]
            running_sd += layer.thickness_m * layer.material.mu
        vapor = p_out + (p_in - p_out) * running_sd / total_sd
        psat = saturation_vapor_pressure_pa(thermal_row.temperature_c)
        rh = relative_humidity(thermal_row.temperature_c, vapor)
        margin = psat - vapor
        rows.append(
            GlaserInterface(
                index=thermal_row.index,
                x_m=thermal_row.x_m,
                temperature_c=thermal_row.temperature_c,
                vapor_pressure_pa=vapor,
                saturation_pressure_pa=psat,
                relative_humidity=rh,
                margin_pa=margin,
                condensation_risk=vapor > psat,
                sd_running_m=running_sd,
            )
        )
    warnings = ("Stationary Glaser: no capillary transport, sorption redistribution, rain, solar or transient storage.",)
    return GlaserResult(tuple(rows), any(row.condensation_risk for row in rows), max(row.relative_humidity for row in rows), warnings)
