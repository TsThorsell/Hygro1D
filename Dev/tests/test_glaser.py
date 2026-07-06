from hygro1d.glaser import calculate_glaser
from hygro1d.models import Assembly, Layer, Material
from hygro1d.psychrometrics import vapor_pressure_pa


def test_glaser_dry_reference_case_has_no_condensation():
    material = Material("solid", 1000, 1000, 0.5, 10)
    assembly = Assembly((Layer("solid", material, 0.1),))

    result = calculate_glaser(assembly, 20, 0.4, 10, 0.5)

    assert not result.condensation_risk
    assert all(row.margin_pa > 0 for row in result.interfaces)


def test_glaser_vapor_pressure_linear_over_sd():
    material = Material("solid", 1000, 1000, 0.5, 10)
    assembly = Assembly((Layer("a", material, 0.1), Layer("b", material, 0.2),))
    p_in = vapor_pressure_pa(20, 0.5)
    p_out = vapor_pressure_pa(0, 0.8)

    result = calculate_glaser(assembly, 20, 0.5, 0, 0.8)

    expected_first = p_out + (p_in - p_out) * (1 / 3)
    assert result.interfaces[1].vapor_pressure_pa == pytest_approx(expected_first, 0.001)


def test_glaser_flags_cold_condensation_risk():
    insulation = Material("insulation", 30, 1000, 0.04, 1)
    vapor_tight = Material("vapor_tight", 1200, 1000, 0.2, 100000)
    assembly = Assembly((Layer("vapor_tight", vapor_tight, 0.001), Layer("insulation", insulation, 0.3)))

    result = calculate_glaser(assembly, 20, 0.9, -15, 0.8)

    assert result.condensation_risk
    assert any(row.condensation_risk for row in result.interfaces)


def pytest_approx(expected, rel):
    import pytest

    return pytest.approx(expected, rel=rel)
