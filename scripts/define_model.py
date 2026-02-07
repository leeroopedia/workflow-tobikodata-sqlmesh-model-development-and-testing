#!/usr/bin/env python3
"""Scaffold a new SQLMesh model definition.

Creates a SQL model file with the correct MODEL block syntax and a
placeholder query. Supports all standard model kinds.

Usage:
    python scripts/define_model.py --project-path examples/sample_project --model-name my_schema.my_model
    python scripts/define_model.py --project-path examples/sample_project --model-name my_schema.events --kind INCREMENTAL_BY_TIME_RANGE --grain event_id event_date
    python scripts/define_model.py --help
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
        "--model-name",
        required=True,
        help="Fully qualified model name (e.g., 'my_schema.my_model').",
    )
    parser.add_argument(
        "--kind",
        default="FULL",
        choices=[
            "FULL",
            "INCREMENTAL_BY_TIME_RANGE",
            "INCREMENTAL_BY_UNIQUE_KEY",
            "SCD_TYPE_2",
            "VIEW",
            "EMBEDDED",
        ],
        help="Model kind (default: FULL).",
    )
    parser.add_argument(
        "--cron",
        default="@daily",
        help="Cron schedule (default: '@daily').",
    )
    parser.add_argument(
        "--grain",
        nargs="*",
        help="Grain columns (e.g., --grain customer_id event_date).",
    )
    parser.add_argument(
        "--owner",
        help="Model owner identifier.",
    )
    parser.add_argument(
        "--dialect",
        help="SQL dialect override (e.g., duckdb, snowflake, bigquery).",
    )
    parser.add_argument(
        "--description",
        help="Human-readable model description.",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        dest="list_models",
        help="List existing models instead of creating a new one.",
    )
    args = parser.parse_args()

    from src.model_dev.model_builder import list_models, scaffold_model_file

    if args.list_models:
        models = list_models(Path(args.project_path))
        if models:
            logger.info("Models in %s:", args.project_path)
            for m in models:
                logger.info("  - %s (%s)", m["name"], m["path"])
        else:
            logger.info("No models found in %s", args.project_path)
        return

    path = scaffold_model_file(
        project_path=Path(args.project_path),
        model_name=args.model_name,
        kind=args.kind,
        cron=args.cron,
        grain=args.grain,
        owner=args.owner,
        dialect=args.dialect,
        description=args.description,
    )
    logger.info("Model file created: %s", path)


if __name__ == "__main__":
    main()
