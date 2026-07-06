from hygro1d.io import project_from_mapping


def test_inline_climate_series_step_function():
    project = {
        "materials": {
            "solid": {
                "name": "solid",
                "density_kg_m3": 800,
                "heat_capacity_j_kgk": 1000,
                "conductivity_w_mk": 0.2,
                "mu": 10,
            }
        },
        "assembly": {"layers": [{"name": "solid", "material": "solid", "thickness_m": 0.1}]},
        "climate": {
            "hours": 24,
            "exterior": {
                "series": [
                    {"hour": 0, "temp_c": 20, "rh": 0.5},
                    {"hour": 22, "temp_c": -5, "rh": 1.0},
                ]
            },
            "interior": {"temp_c": 21, "rh": 0.45},
        },
        "surface": {"exterior": {"heat_transfer_w_m2k": 20}, "interior": {"heat_transfer_w_m2k": 8}},
        "simulation": {"hours": 24},
    }

    _, exterior, *_ = project_from_mapping(project)

    assert exterior[0].temp_c == 20
    assert exterior[21].temp_c == 20
    assert exterior[22].temp_c == -5
    assert exterior[22].rh == 1.0
