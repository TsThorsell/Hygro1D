from hygro1d.psychrometrics import absolute_humidity_kg_m3, dew_point_c, saturation_vapor_pressure_pa


def test_saturation_vapor_pressure_at_20c():
    assert saturation_vapor_pressure_pa(20.0) == pytest_approx(2333.0, 0.02)


def test_dew_point_reasonable():
    assert dew_point_c(20.0, 0.5) == pytest_approx(9.3, 0.08)


def test_absolute_humidity_reasonable():
    assert absolute_humidity_kg_m3(20.0, 0.5) == pytest_approx(0.00865, 0.05)


def pytest_approx(expected, rel):
    import pytest

    return pytest.approx(expected, rel=rel)
