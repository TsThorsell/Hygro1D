"""Climate records and simple WAC/KLI-style parser."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from .psychrometrics import clamp_rh


@dataclass(frozen=True)
class ClimateRecord:
    hour: int
    temp_c: float
    rh: float
    direct_solar_w_m2: float = 0.0
    diffuse_solar_w_m2: float = 0.0
    global_solar_w_m2: float = 0.0
    longwave_w_m2: float | None = None
    rain_mm_h: float = 0.0
    wind_speed_m_s: float = 0.0
    wind_direction_deg: float = 0.0

    @property
    def solar_w_m2(self) -> float:
        if self.global_solar_w_m2:
            return self.global_solar_w_m2
        return self.direct_solar_w_m2 + self.diffuse_solar_w_m2


def constant_climate(hours: int, temp_c: float, rh: float) -> list[ClimateRecord]:
    return [ClimateRecord(hour=i, temp_c=temp_c, rh=clamp_rh(rh)) for i in range(hours)]


def read_climate_file(path: str | Path) -> list[ClimateRecord]:
    """Read a small WAC/KLI-like text file.

    The parser intentionally accepts common simple exports: a header row with
    names such as temp/rh/global_solar, followed by comma, semicolon, tab or
    whitespace separated values. Full WUFI weather parsing should be added as
    validated fixtures become available.
    """
    text = Path(path).read_text(encoding="utf-8-sig")
    rows = [line.strip() for line in text.splitlines() if line.strip() and not line.strip().startswith("#")]
    if not rows:
        return []
    header = _split(rows[0])
    if not _looks_like_header(header):
        header = ["hour", "temp_c", "rh", "global_solar_w_m2", "rain_mm_h", "wind_speed_m_s", "wind_direction_deg"]
        data_rows = rows
    else:
        data_rows = rows[1:]
    normalized = [_normalize_name(h) for h in header]
    records: list[ClimateRecord] = []
    for index, row in enumerate(data_rows):
        values = _split(row)
        if len(values) < 2:
            continue
        data = {name: _to_float(values[i]) for i, name in enumerate(normalized) if i < len(values)}
        records.append(
            ClimateRecord(
                hour=int(data.get("hour", index)),
                temp_c=data.get("temp_c", data.get("temperature", 0.0)),
                rh=clamp_rh(data.get("rh", data.get("relative_humidity", 0.8))),
                direct_solar_w_m2=data.get("direct_solar_w_m2", 0.0),
                diffuse_solar_w_m2=data.get("diffuse_solar_w_m2", 0.0),
                global_solar_w_m2=data.get("global_solar_w_m2", data.get("solar_w_m2", 0.0)),
                longwave_w_m2=data.get("longwave_w_m2"),
                rain_mm_h=data.get("rain_mm_h", 0.0),
                wind_speed_m_s=data.get("wind_speed_m_s", 0.0),
                wind_direction_deg=data.get("wind_direction_deg", 0.0),
            )
        )
    return records


def repeat_to_length(records: Iterable[ClimateRecord], hours: int) -> list[ClimateRecord]:
    source = list(records)
    if not source:
        raise ValueError("climate records are empty")
    return [source[i % len(source)] for i in range(hours)]


def _split(line: str) -> list[str]:
    for sep in (";", ",", "\t"):
        if sep in line:
            return [part.strip() for part in line.split(sep)]
    return line.split()


def _looks_like_header(values: list[str]) -> bool:
    return any(any(ch.isalpha() for ch in value) for value in values)


def _normalize_name(value: str) -> str:
    key = value.strip().lower().replace(" ", "_").replace("[", "").replace("]", "").replace("/", "_")
    aliases = {
        "t": "temp_c",
        "temperature": "temp_c",
        "temperature_c": "temp_c",
        "relative_humidity": "rh",
        "relhum": "rh",
        "global_radiation": "global_solar_w_m2",
        "solar": "global_solar_w_m2",
        "rain": "rain_mm_h",
        "wind": "wind_speed_m_s",
        "wind_speed": "wind_speed_m_s",
        "wind_direction": "wind_direction_deg",
    }
    return aliases.get(key, key)


def _to_float(value: str) -> float:
    return float(value.replace(",", "."))
