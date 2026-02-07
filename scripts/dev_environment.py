#!/usr/bin/env python3
"""Create a development environment and explore model data.

Supports creating isolated dev environments, rendering compiled SQL,
and evaluating models to view results.

Usage:
    python scripts/dev_environment.py --project-path examples/sample_project --env-name dev
    python scripts/dev_environment.py --project-path examples/sample_project --render my_schema.my_model
    python scripts/dev_environment.py --project-path examples/sample_project --evaluate my_schema.my_model --start 2024-01-01 --end 2024-01-07
    python scripts/dev_environment.py --help
"""

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--project-path",
        required=True,
        help="Path to the SQLMesh project directory.",
    )
    parser.add_argument(
        "--env-name",
        default="dev",
        help="Development environment name (default: dev).",
    )
    parser.add_argument(
        "--start",
        help="Backfill or evaluation start date (e.g., '2024-01-01').",
    )
    parser.add_argument(
        "--end",
        help="Backfill or evaluation end date (e.g., '2024-01-07').",
    )
    parser.add_argument(
        "--create",
        action="store_true",
        help="Create the development environment.",
    )
    parser.add_argument(
        "--render",
        metavar="MODEL_NAME",
        help="Render compiled SQL for a model.",
    )
    parser.add_argument(
        "--evaluate",
        metavar="MODEL_NAME",
        help="Evaluate a model and display results.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=20,
        help="Row limit for --evaluate (default: 20).",
    )
    parser.add_argument(
        "--expand",
        action="store_true",
        help="Expand upstream model references in --render.",
    )
    parser.add_argument(
        "--query",
        help="Run an arbitrary SQL query against the engine.",
    )
    parser.add_argument(
        "--invalidate",
        action="store_true",
        help="Invalidate and clean up the dev environment.",
    )
    args = parser.parse_args()

    if args.invalidate:
        from src.deployment.promoter import invalidate_environment

        invalidate_environment(
            project_path=args.project_path,
            environment=args.env_name,
            sync=True,
        )
        return

    if args.render:
        from src.validation.data_validator import render_model

        sql = render_model(
            project_path=args.project_path,
            model_name=args.render,
            start=args.start,
            end=args.end,
            expand=args.expand,
        )
        print(sql)
        return

    if args.evaluate:
        if not args.start or not args.end:
            parser.error("--start and --end are required with --evaluate")

        from src.validation.data_validator import evaluate_model

        df = evaluate_model(
            project_path=args.project_path,
            model_name=args.evaluate,
            start=args.start,
            end=args.end,
            limit=args.limit,
        )
        print(df.to_string(index=False))
        return

    if args.query:
        from src.validation.data_validator import fetch_query

        df = fetch_query(
            project_path=args.project_path,
            query=args.query,
        )
        print(df.to_string(index=False))
        return

    if args.create or True:
        from src.deployment.promoter import create_dev_environment

        create_dev_environment(
            project_path=args.project_path,
            environment=args.env_name,
            start=args.start,
            end=args.end,
            auto_apply=True,
        )


if __name__ == "__main__":
    main()
