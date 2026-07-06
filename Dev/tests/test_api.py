from fastapi.testclient import TestClient

from hygro1d.api import create_app


def _project(hours=24):
    return {
        "materials": {
            "solid": {
                "name": "solid",
                "density_kg_m3": 800,
                "heat_capacity_j_kgk": 1000,
                "conductivity_w_mk": 0.2,
                "mu": 10,
                "porosity_m3_m3": 0.4,
            }
        },
        "assembly": {"layers": [{"name": "solid", "material": "solid", "thickness_m": 0.2, "cells": 3}]},
        "climate": {"hours": hours, "exterior": {"temp_c": 0, "rh": 0.8}, "interior": {"temp_c": 20, "rh": 0.45}},
        "surface": {"exterior": {"heat_transfer_w_m2k": 20}, "interior": {"heat_transfer_w_m2k": 8}},
        "simulation": {"hours": hours, "initial_temp_c": 10, "initial_rh": 0.6},
    }


def test_api_u_value():
    client = TestClient(create_app())

    response = client.post("/api/calculate/u-value", json={"project": _project()})

    assert response.status_code == 200
    assert response.json()["u_value_w_m2k"] > 0


def test_api_glaser():
    client = TestClient(create_app())

    response = client.post("/api/calculate/glaser", json={"project": _project()})

    assert response.status_code == 200
    assert "interfaces" in response.json()


def test_api_transient():
    client = TestClient(create_app())

    response = client.post("/api/calculate/transient", json={"project": _project(4)})

    assert response.status_code == 200
    assert len(response.json()["nodes"]) == 15
    assert len(response.json()["boundary_conditions"]["exterior"]) == 4
    assert response.json()["boundary_conditions"]["exterior"][0]["temp_c"] == 0
