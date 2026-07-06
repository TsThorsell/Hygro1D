"""Material import/export helpers."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path

from .models import Material, SorptionPoint


def read_material_json(path: str | Path) -> Material:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return material_from_mapping(data)


def material_from_mapping(data: dict) -> Material:
    sorption = tuple(
        SorptionPoint(float(point["rh"]), float(point["water_content_kg_m3"]))
        for point in data.get("sorption", [])
    )
    return Material(
        name=str(data["name"]),
        density_kg_m3=float(data["density_kg_m3"]),
        heat_capacity_j_kgk=float(data.get("heat_capacity_j_kgk", data.get("specific_heat_j_kgk", 850.0))),
        conductivity_w_mk=float(data["conductivity_w_mk"]),
        mu=float(data["mu"]),
        porosity_m3_m3=float(data.get("porosity_m3_m3", 0.0)),
        sorption=sorption,
    )


def read_wufi_material_xml(path: str | Path) -> Material:
    """Read a WUFI-exported material XML when common tags are present.

    WUFI XML exports vary by version/vendor. This parser searches by semantic
    tag fragments and is deliberately conservative: missing core properties
    raise a clear error instead of guessing.
    """
    root = ET.parse(path).getroot()
    values = {_clean_tag(elem.tag): (elem.text or "").strip() for elem in root.iter() if elem.text and elem.text.strip()}
    name = _first(values, "name", "materialname", "designation") or Path(path).stem
    density = _required_float(values, "density", "bulkdensity", "rho")
    heat_capacity = _first_float(values, "heatcapacity", "specificheatcapacity", "c") or 850.0
    conductivity = _required_float(values, "conductivity", "thermalconductivity", "lambda")
    mu = _required_float(values, "mu", "water vapour diffusion resistance factor", "diffusionresistance")
    porosity = _first_float(values, "porosity", "freewatersaturation") or 0.0
    sorption = tuple(_read_sorption_points(root))
    return Material(name, density, heat_capacity, conductivity, mu, porosity, sorption)


def _read_sorption_points(root: ET.Element) -> list[SorptionPoint]:
    points: list[SorptionPoint] = []
    for elem in root.iter():
        tag = _clean_tag(elem.tag)
        if "sorption" not in tag and "moisturestorage" not in tag:
            continue
        numbers = [_to_float(part) for part in (elem.text or "").replace(";", " ").replace(",", ".").split()]
        if len(numbers) >= 2 and len(numbers) % 2 == 0:
            for rh, water in zip(numbers[0::2], numbers[1::2]):
                points.append(SorptionPoint(rh / 100.0 if rh > 1.5 else rh, water))
    return points


def _clean_tag(tag: str) -> str:
    return tag.split("}")[-1].lower().replace("_", "").replace("-", "").strip()


def _first(values: dict[str, str], *names: str) -> str | None:
    targets = {_clean_tag(name) for name in names}
    for key, value in values.items():
        if key in targets or any(target in key for target in targets):
            return value
    return None


def _first_float(values: dict[str, str], *names: str) -> float | None:
    value = _first(values, *names)
    if value is None:
        return None
    return _to_float(value)


def _required_float(values: dict[str, str], *names: str) -> float:
    value = _first_float(values, *names)
    if value is None:
        raise ValueError(f"missing required material property: {'/'.join(names)}")
    return value


def _to_float(value: str) -> float:
    return float(str(value).replace(",", ".").split()[0])
