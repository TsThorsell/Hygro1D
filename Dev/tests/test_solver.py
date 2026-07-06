from hygro1d.climate import constant_climate
from hygro1d.models import Assembly, BoundaryConditions, Layer, Material, SimulationConfig, SurfaceSettings
from hygro1d.solver import run_simulation, steady_glaser


def test_steady_glaser_profile_is_linear_in_sd():
    material = Material("test", 1000, 1000, 0.2, 10)
    assembly = Assembly((Layer("a", material, 0.1), Layer("b", material, 0.2),))

    profile = steady_glaser(assembly, 20, 0.5, 0, 0.8)

    assert len(profile) == 3
    first_drop = profile[1]["vapor_pressure_pa"] - profile[0]["vapor_pressure_pa"]
    total_drop = profile[-1]["vapor_pressure_pa"] - profile[0]["vapor_pressure_pa"]
    assert first_drop / total_drop == pytest_approx(1 / 3, 0.02)


def test_transient_wall_runs_and_stays_bounded():
    material = Material(
        "solid",
        density_kg_m3=800,
        heat_capacity_j_kgk=1000,
        conductivity_w_mk=0.2,
        mu=10,
        porosity_m3_m3=0.4,
    )
    assembly = Assembly((Layer("solid", material, 0.2, cells=5),))
    bc = BoundaryConditions(
        exterior=SurfaceSettings(heat_transfer_w_m2k=20, vapor_transfer_s_m=0.0),
        interior=SurfaceSettings(heat_transfer_w_m2k=8, vapor_transfer_s_m=0.0),
    )
    result = run_simulation(
        assembly,
        constant_climate(48, 0, 0.8),
        constant_climate(48, 20, 0.45),
        bc,
        SimulationConfig(hours=48, initial_temp_c=10, initial_rh=0.6),
    )

    assert len(result.nodes) == (48 + 1) * 5
    assert all(-1 <= row.rh <= 1.05 for row in result.nodes)
    assert all(-5 <= row.temp_c <= 25 for row in result.nodes)


def test_default_initial_state_uses_stationary_profile():
    material = Material("solid", 800, 1000, 0.2, 10, porosity_m3_m3=0.4)
    assembly = Assembly((Layer("solid", material, 0.2, cells=3),))
    bc = BoundaryConditions(
        exterior=SurfaceSettings(heat_transfer_w_m2k=20),
        interior=SurfaceSettings(heat_transfer_w_m2k=8),
    )

    result = run_simulation(
        assembly,
        constant_climate(1, 0, 0.8),
        constant_climate(1, 20, 0.45),
        bc,
        SimulationConfig(hours=1, initial_temp_c=10, initial_rh=0.6),
    )
    start = [row for row in result.nodes if row.hour == 0]

    assert start[0].temp_c < start[-1].temp_c
    assert start[0].temp_c != pytest_approx(10, 0.001)


def test_constant_initial_state_remains_available():
    material = Material("solid", 800, 1000, 0.2, 10, porosity_m3_m3=0.4)
    assembly = Assembly((Layer("solid", material, 0.2, cells=3),))
    bc = BoundaryConditions(
        exterior=SurfaceSettings(heat_transfer_w_m2k=20),
        interior=SurfaceSettings(heat_transfer_w_m2k=8),
    )

    result = run_simulation(
        assembly,
        constant_climate(1, 0, 0.8),
        constant_climate(1, 20, 0.45),
        bc,
        SimulationConfig(hours=1, initial_temp_c=10, initial_rh=0.6, initial_mode="constant"),
    )
    start = [row for row in result.nodes if row.hour == 0]

    assert all(row.temp_c == pytest_approx(10, 0.001) for row in start)
    assert all(row.rh == pytest_approx(0.6, 0.001) for row in start)


def test_transient_runs_full_year_without_negative_condensate():
    material = Material(
        "solid",
        density_kg_m3=800,
        heat_capacity_j_kgk=1000,
        conductivity_w_mk=0.2,
        mu=10,
        porosity_m3_m3=0.4,
    )
    assembly = Assembly((Layer("solid", material, 0.2, cells=3),))
    bc = BoundaryConditions(
        exterior=SurfaceSettings(heat_transfer_w_m2k=20, vapor_transfer_s_m=0.0),
        interior=SurfaceSettings(heat_transfer_w_m2k=8, vapor_transfer_s_m=0.0),
    )

    result = run_simulation(
        assembly,
        constant_climate(8760, 0, 0.8),
        constant_climate(8760, 20, 0.45),
        bc,
        SimulationConfig(hours=8760, initial_temp_c=10, initial_rh=0.6),
    )

    assert len(result.nodes) == (8760 + 1) * 3
    assert all(row.condensate_kg_m3 >= 0 for row in result.nodes)


def pytest_approx(expected, rel):
    import pytest

    return pytest.approx(expected, rel=rel)
