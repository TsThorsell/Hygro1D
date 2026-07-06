"""Command-line interface for Hygro1D."""

from __future__ import annotations

import argparse

from .io import load_project
from .solver import run_simulation


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="hygro1d")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="run a project JSON file")
    run.add_argument("project")
    run.add_argument("--out", required=True, help="output prefix")
    run.add_argument("--parquet", action="store_true", help="also write parquet files")
    args = parser.parse_args(argv)

    if args.command == "run":
        assembly, exterior, interior, boundaries, config = load_project(args.project)
        result = run_simulation(assembly, exterior, interior, boundaries, config)
        result.write_csv(args.out)
        if args.parquet:
            result.write_parquet(args.out)
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
