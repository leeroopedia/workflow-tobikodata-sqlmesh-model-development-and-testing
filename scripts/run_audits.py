#!/usr/bin/env python3
"""Run data quality audits against SQLMesh model data.

Executes built-in and custom SQL audits for a specified time range.
Built-in audits include NOT_NULL, UNIQUE_VALUES, and ACCEPTED_VALUES.
Custom audits are SQL files in the project's audits/ directory.

Usage:
    python scripts/run_audits.py --project-path examples/sample_project --start 2024-01-01 --end 2024-01-07
    python scripts/run_audits.py --project-path examples/sample_project --start 2024-01-01 --end 2024-01-07 --models my_schema.orders
    python scripts/run_audits.py --help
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
        "--start",
        required=True,
        help="Audit interval start date (e.g., '2024-01-01').",
    )
    parser.add_argument(
        "--end",
        required=True,
        help="Audit interval end date (e.g., '2024-01-07').",
    )
    parser.add_argument(
        "--models",
        nargs="*",
        help="Specific models to audit (default: all models).",
    )
    parser.add_argument(
        "--execution-time",
        help="Reference timestamp for execution. Defaults to now.",
    )
    args = parser.parse_args()

    from src.validation.data_validator import run_audits

    passed = run_audits(
        project_path=args.project_path,
        start=args.start,
        end=args.end,
        models=args.models,
        execution_time=args.execution_time,
    )

    if passed:
        logger.info("All audits passed.")
        sys.exit(0)
    else:
        logger.error("One or more audits failed.")
        sys.exit(1)


if __name__ == "__main__":
    main()
