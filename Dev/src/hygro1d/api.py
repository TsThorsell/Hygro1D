"""FastAPI application for local Hygro1D use."""

from __future__ import annotations

from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .glaser import calculate_glaser
from .io import project_from_mapping
from .thermal import calculate_u_value
from .transient import calculate_transient
from .climate import repeat_to_length


class ProjectPayload(BaseModel):
    project: dict[str, Any]


class LoadProjectRequest(BaseModel):
    path: str


class SaveProjectRequest(BaseModel):
    path: str
    project: dict[str, Any]


class UValueRequest(ProjectPayload):
    indoor_temp_c: float = 20.0
    outdoor_temp_c: float = 0.0
    rsi_m2k_w: float | None = 0.13
    rse_m2k_w: float | None = 0.04
    h_i_w_m2k: float | None = None
    h_e_w_m2k: float | None = None


class GlaserRequest(ProjectPayload):
    indoor_temp_c: float = 20.0
    indoor_rh: float = Field(default=0.5, ge=0)
    outdoor_temp_c: float = 0.0
    outdoor_rh: float = Field(default=0.8, ge=0)
    rsi_m2k_w: float = 0.13
    rse_m2k_w: float = 0.04
    sd_inside_m: float = 0.0
    sd_outside_m: float = 0.0


def create_app() -> FastAPI:
    app = FastAPI(title="Hygro1D", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/api/calculate/u-value")
    def u_value(request: UValueRequest) -> dict[str, Any]:
        assembly, *_ = _project(request.project)
        return _to_jsonable(
            calculate_u_value(
                assembly,
                request.rsi_m2k_w,
                request.rse_m2k_w,
                request.h_i_w_m2k,
                request.h_e_w_m2k,
                request.indoor_temp_c,
                request.outdoor_temp_c,
            )
        )

    @app.post("/api/calculate/glaser")
    def glaser(request: GlaserRequest) -> dict[str, Any]:
        assembly, *_ = _project(request.project)
        return _to_jsonable(
            calculate_glaser(
                assembly,
                request.indoor_temp_c,
                request.indoor_rh,
                request.outdoor_temp_c,
                request.outdoor_rh,
                request.rsi_m2k_w,
                request.rse_m2k_w,
                request.sd_inside_m,
                request.sd_outside_m,
            )
        )

    @app.post("/api/calculate/transient")
    def transient(request: ProjectPayload) -> dict[str, Any]:
        assembly, exterior, interior, boundaries, config = _project(request.project)
        result = calculate_transient(assembly, exterior, interior, boundaries, config)
        exterior_used = repeat_to_length(exterior, config.hours)
        interior_used = repeat_to_length(interior, config.hours)
        return {
            "warnings": list(result.warnings),
            "boundary_conditions": {
                "exterior": [_climate_row(row, hour) for hour, row in enumerate(exterior_used)],
                "interior": [_climate_row(row, hour) for hour, row in enumerate(interior_used)],
            },
            "nodes": [_to_jsonable(row) for row in result.nodes],
            "layers": [_to_jsonable(row) for row in result.layers],
        }

    @app.post("/api/projects/load")
    def load_project(request: LoadProjectRequest) -> dict[str, Any]:
        path = Path(request.path)
        if not path.exists():
            raise HTTPException(status_code=404, detail="project file not found")
        try:
            import json

            return json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/projects/save")
    def save_project(request: SaveProjectRequest) -> dict[str, str]:
        try:
            import json

            path = Path(request.path)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(request.project, indent=2), encoding="utf-8")
            return {"status": "saved", "path": str(path)}
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    static_dir = Path(__file__).resolve().parent / "web_static"
    if static_dir.exists():
        app.mount("/assets", StaticFiles(directory=static_dir / "assets"), name="assets") if (static_dir / "assets").exists() else None

        @app.get("/")
        def index() -> FileResponse:
            return FileResponse(static_dir / "index.html")

    return app


def _project(project: dict[str, Any]):
    try:
        return project_from_mapping(project)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=str(exc)) from exc


def _to_jsonable(value: Any) -> Any:
    if is_dataclass(value):
        return {key: _to_jsonable(item) for key, item in asdict(value).items()}
    if isinstance(value, (list, tuple)):
        return [_to_jsonable(item) for item in value]
    if isinstance(value, dict):
        return {key: _to_jsonable(item) for key, item in value.items()}
    return value


def _climate_row(row: Any, hour: int) -> dict[str, Any]:
    return {
        "hour": hour,
        "temp_c": row.temp_c,
        "rh": row.rh,
        "solar_w_m2": row.solar_w_m2,
        "rain_mm_h": row.rain_mm_h,
        "wind_speed_m_s": row.wind_speed_m_s,
    }


app = create_app()
