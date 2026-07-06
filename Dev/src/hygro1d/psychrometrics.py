"""Psychrometric helper functions in SI units."""

from __future__ import annotations

import math

R_V = 461.5
P_ATM = 101_325.0


def saturation_vapor_pressure_pa(temp_c: float) -> float:
    """Return saturation vapor pressure over water/ice in Pa."""
    if temp_c >= 0.0:
        return 610.94 * math.exp((17.625 * temp_c) / (temp_c + 243.04))
    return 610.94 * math.exp((22.587 * temp_c) / (temp_c + 273.86))


def vapor_pressure_pa(temp_c: float, rh: float) -> float:
    """Return vapor pressure in Pa. RH may be 0..1 or 0..100."""
    rh_frac = normalize_rh(rh)
    return rh_frac * saturation_vapor_pressure_pa(temp_c)


def relative_humidity(temp_c: float, vapor_pressure: float) -> float:
    return vapor_pressure / saturation_vapor_pressure_pa(temp_c)


def absolute_humidity_kg_m3(temp_c: float, rh: float) -> float:
    temp_k = temp_c + 273.15
    return vapor_pressure_pa(temp_c, rh) / (R_V * temp_k)


def dew_point_c(temp_c: float, rh: float) -> float:
    rh_frac = max(1e-9, min(1.0, normalize_rh(rh)))
    if temp_c >= 0.0:
        a, b = 17.625, 243.04
    else:
        a, b = 22.587, 273.86
    gamma = math.log(rh_frac) + (a * temp_c) / (b + temp_c)
    return (b * gamma) / (a - gamma)


def normalize_rh(rh: float) -> float:
    if rh > 1.5:
        return rh / 100.0
    return rh


def clamp_rh(rh: float, lower: float = 0.0, upper: float = 1.0) -> float:
    return max(lower, min(upper, normalize_rh(rh)))
