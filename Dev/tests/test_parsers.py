from pathlib import Path

from hygro1d.climate import read_climate_file
from hygro1d.materials import read_wufi_material_xml


def test_reads_header_climate_file(tmp_path: Path):
    file = tmp_path / "sample.wac"
    file.write_text("hour;temp_c;rh;global_solar_w_m2\n0;20;50;120\n1;19;0.60;0\n", encoding="utf-8")

    rows = read_climate_file(file)

    assert len(rows) == 2
    assert rows[0].temp_c == 20
    assert rows[0].rh == 0.5
    assert rows[0].solar_w_m2 == 120
    assert rows[1].rh == 0.6


def test_reads_simple_wufi_material_xml(tmp_path: Path):
    file = tmp_path / "material.xml"
    file.write_text(
        """
        <Material>
          <Name>Example board</Name>
          <Density>450</Density>
          <HeatCapacity>1600</HeatCapacity>
          <ThermalConductivity>0.13</ThermalConductivity>
          <Mu>8</Mu>
          <Porosity>0.6</Porosity>
          <SorptionCurve>0.5 20 0.8 55</SorptionCurve>
        </Material>
        """,
        encoding="utf-8",
    )

    material = read_wufi_material_xml(file)

    assert material.name == "Example board"
    assert material.density_kg_m3 == 450
    assert material.conductivity_w_mk == 0.13
    assert material.mu == 8
    assert material.water_content(0.8) == 55
