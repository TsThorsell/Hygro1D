"""Run the local Hygro1D web application."""

from __future__ import annotations


def main() -> int:
    import uvicorn

    uvicorn.run("hygro1d.api:app", host="127.0.0.1", port=8010, reload=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
