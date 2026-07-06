from hygro1d.models import Assembly, Layer, Material
from hygro1d.thermal import calculate_u_value


def test_u_value_homogeneous_layer():
    material = Material("insulation", 30, 1000, 0.04, 1)
    assembly = Assembly((Layer("insulation", material, 0.2),))

    result = calculate_u_value(assembly, rsi_m2k_w=0.13, rse_m2k_w=0.04)

    assert result.total_resistance_m2k_w == pytest_approx(5.17, 0.001)
    assert result.u_value_w_m2k == pytest_approx(1 / 5.17, 0.001)


def test_u_value_multilayer():
    brick = Material("brick", 1800, 850, 0.8, 10)
    wool = Material("wool", 35, 840, 0.04, 1)
    assembly = Assembly((Layer("brick", brick, 0.1), Layer("wool", wool, 0.2),))

    result = calculate_u_value(assembly, rsi_m2k_w=0.13, rse_m2k_w=0.04)

    assert result.total_resistance_m2k_w == pytest_approx(5.295, 0.001)
    assert result.u_value_w_m2k == pytest_approx(1 / 5.295, 0.001)


def test_u_value_surface_coefficients():
    material = Material("solid", 1000, 1000, 0.5, 5)
    assembly = Assembly((Layer("solid", material, 0.1),))

    result = calculate_u_value(assembly, rsi_m2k_w=None, rse_m2k_w=None, h_i_w_m2k=8, h_e_w_m2k=25)

    assert result.rsi_m2k_w == pytest_approx(0.125, 0.001)
    assert result.rse_m2k_w == pytest_approx(0.04, 0.001)
    assert result.u_value_w_m2k == pytest_approx(1 / 0.365, 0.001)


def test_temperature_profile_runs_exterior_to_interior():
    material = Material("solid", 1000, 1000, 0.5, 5)
    assembly = Assembly((Layer("solid", material, 0.1),))

    result = calculate_u_value(assembly, rsi_m2k_w=0.13, rse_m2k_w=0.04, indoor_temp_c=20, outdoor_temp_c=-5)

    assert result.interfaces[0].temperature_c < 0
    assert result.interfaces[-1].temperature_c > 10
    assert result.interfaces[0].temperature_c < result.interfaces[-1].temperature_c


def pytest_approx(expected, rel):
    import pytest

    return pytest.approx(expected, rel=rel)
