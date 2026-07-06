"""Stationary thermal calculations."""

from __future__ import annotations

from dataclasses import dataclass

from .models import Assembly


@dataclass(frozen=True)
class ThermalInterface:
    index: int
    x_m: float
    temperature_c: float
    thermal_resistance_m2k_w: float


@dataclass(frozen=True)
class UValueResult:
    rsi_m2k_w: float
    rse_m2k_w: float
    layer_resistance_m2k_w: float
    total_resistance_m2k_w: float
    u_value_w_m2k: float
    interfaces: tuple[ThermalInterface, ...]


def surface_resistance(value: float | None = None, h_w_m2k: float | None = None) -> float:
    if value is not None:
        if value < 0:
            raise ValueError("surface resistance must be non-negative")
        return value
    if h_w_m2k is None or h_w_m2k <= 0:
        raise ValueError("either a non-negative R value or a positive h value is required")
    return 1.0 / h_w_m2k


def layer_resistance_m2k_w(assembly: Assembly) -> float:
    total = 0.0
    for layer in assembly.layers:
        if layer.material.conductivity_w_mk <= 0:
            raise ValueError(f"layer {layer.name} has non-positive conductivity")
        total += layer.thickness_m / layer.material.conductivity_w_mk
    return total


def calculate_u_value(
    assembly: Assembly,
    rsi_m2k_w: float | None = 0.13,
    rse_m2k_w: float | None = 0.04,
    h_i_w_m2k: float | None = None,
    h_e_w_m2k: float | None = None,
    indoor_temp_c: float = 20.0,
    outdoor_temp_c: float = 0.0,
) -> UValueResult:
    rsi = surface_resistance(rsi_m2k_w, h_i_w_m2k)
    rse = surface_resistance(rse_m2k_w, h_e_w_m2k)
    layer_r = layer_resistance_m2k_w(assembly)
    total_r = rsi + layer_r + rse
    if total_r <= 0:
        raise ValueError("total thermal resistance must be positive")
    u_value = 1.0 / total_r
    interfaces = temperature_profile(assembly, indoor_temp_c, outdoor_temp_c, rsi, rse)
    return UValueResult(rsi, rse, layer_r, total_r, u_value, tuple(interfaces))


def temperature_profile(
    assembly: Assembly,
    indoor_temp_c: float,
    outdoor_temp_c: float,
    rsi_m2k_w: float = 0.13,
    rse_m2k_w: float = 0.04,
) -> list[ThermalInterface]:
    total_r = rsi_m2k_w + layer_resistance_m2k_w(assembly) + rse_m2k_w
    delta_t = indoor_temp_c - outdoor_temp_c
    running_r = rse_m2k_w
    rows = [ThermalInterface(0, 0.0, outdoor_temp_c + delta_t * running_r / total_r, running_r)]
    x = 0.0
    for idx, layer in enumerate(assembly.layers, start=1):
        x += layer.thickness_m
        running_r += layer.thickness_m / layer.material.conductivity_w_mk
        temp = outdoor_temp_c + delta_t * running_r / total_r
        rows.append(ThermalInterface(idx, x, temp, running_r))
    return rows
