"""Project JSON loader."""

from __future__ import annotations

import json
from pathlib import Path

from .climate import ClimateRecord, constant_climate, read_climate_file
from .materials import material_from_mapping, read_material_json, read_wufi_material_xml
from .models import Assembly, BoundaryConditions, Layer, SimulationConfig, SurfaceSettings


def load_project(path: str | Path):
    base = Path(path).resolve().parent
    data = _read_project_mapping(Path(path))
    return project_from_mapping(data, base)


def project_from_mapping(data: dict, base: str | Path = "."):
    base = Path(base).resolve()
    materials = _load_materials(data.get("materials", {}), base)
    layers = []
    for item in data["assembly"]["layers"]:
        mat = materials[item["material"]]
        layers.append(
            Layer(
                name=item["name"],
                material=mat,
                thickness_m=float(item["thickness_m"]),
                cells=int(item.get("cells", 3)),
                layer_type=item.get("type", "solid"),
                air_changes_per_hour=float(item.get("air_changes_per_hour", 0.0)),
            )
        )
    assembly = Assembly(tuple(layers), tuple(data.get("assembly", {}).get("monitor_positions_m", [])))
    climate = data["climate"]
    hours = int(data.get("simulation", {}).get("hours", climate.get("hours", 8760)))
    exterior = _load_climate(climate["exterior"], base, hours)
    interior = _load_climate(climate["interior"], base, hours)
    surface = data["surface"]
    boundaries = BoundaryConditions(
        exterior=_surface(surface["exterior"]),
        interior=_surface(surface["interior"]),
        orientation_deg=float(data.get("orientation", {}).get("azimuth_deg", 0.0)),
        inclination_deg=float(data.get("orientation", {}).get("inclination_deg", 90.0)),
        solar_reduction=float(data.get("orientation", {}).get("solar_reduction", 1.0)),
        sky_temperature_offset_k=float(data.get("surface", {}).get("sky_temperature_offset_k", -6.0)),
    )
    sim = data.get("simulation", {})
    config = SimulationConfig(
        hours=hours,
        timestep_s=float(sim.get("timestep_s", 3600.0)),
        initial_temp_c=float(sim.get("initial_temp_c", 20.0)),
        initial_rh=float(sim.get("initial_rh", 0.8)),
        initial_mode=sim.get("initial_mode", "steady_glaser"),
    )
    return assembly, exterior, interior, boundaries, config


def _read_project_mapping(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() in {".yaml", ".yml"}:
        try:
            import yaml  # type: ignore
        except ImportError as exc:
            raise RuntimeError("YAML project files require optional dependency: PyYAML") from exc
        data = yaml.safe_load(text)
        if not isinstance(data, dict):
            raise ValueError("project YAML must contain a mapping at the root")
        return data
    return json.loads(text)


def _load_materials(data: dict, base: Path) -> dict:
    materials = {}
    for key, value in data.items():
        if isinstance(value, str):
            path = (base / value).resolve()
            materials[key] = read_wufi_material_xml(path) if path.suffix.lower() == ".xml" else read_material_json(path)
        else:
            materials[key] = material_from_mapping(value)
    return materials


def _load_climate(data: dict, base: Path, hours: int) -> list[ClimateRecord]:
    if "file" in data:
        return read_climate_file((base / data["file"]).resolve())
    if "series" in data:
        return _load_climate_series(data["series"], hours)
    return constant_climate(hours, float(data.get("temp_c", 20.0)), float(data.get("rh", 0.5)))


def _load_climate_series(series: list[dict], hours: int) -> list[ClimateRecord]:
    if not series:
        raise ValueError("climate series must contain at least one row")
    sorted_rows = sorted(series, key=lambda row: int(row.get("hour", 0)))
    records: list[ClimateRecord] = []
    current = sorted_rows[0]
    next_index = 1
    for hour in range(hours):
        while next_index < len(sorted_rows) and hour >= int(sorted_rows[next_index].get("hour", 0)):
            current = sorted_rows[next_index]
            next_index += 1
        records.append(
            ClimateRecord(
                hour=hour,
                temp_c=float(current.get("temp_c", 20.0)),
                rh=float(current.get("rh", 0.5)),
                direct_solar_w_m2=float(current.get("direct_solar_w_m2", 0.0)),
                diffuse_solar_w_m2=float(current.get("diffuse_solar_w_m2", 0.0)),
                global_solar_w_m2=float(current.get("global_solar_w_m2", current.get("solar_w_m2", 0.0))),
                longwave_w_m2=current.get("longwave_w_m2"),
                rain_mm_h=float(current.get("rain_mm_h", 0.0)),
                wind_speed_m_s=float(current.get("wind_speed_m_s", 0.0)),
                wind_direction_deg=float(current.get("wind_direction_deg", 0.0)),
            )
        )
    return records


def _surface(data: dict) -> SurfaceSettings:
    return SurfaceSettings(
        heat_transfer_w_m2k=float(data["heat_transfer_w_m2k"]),
        vapor_transfer_s_m=float(data.get("vapor_transfer_s_m", 0.0)),
        shortwave_absorptivity=float(data.get("shortwave_absorptivity", 0.0)),
        longwave_emissivity=float(data.get("longwave_emissivity", 0.9)),
        rain_absorption=float(data.get("rain_absorption", 0.0)),
        explicit_radiation=bool(data.get("explicit_radiation", True)),
    )
