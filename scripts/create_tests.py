#!/usr/bin/env python3
"""Create and run unit tests for SQLMesh models.

Can either auto-generate test fixtures from live data or run existing
YAML-based unit tests.

Usage:
    python scripts/create_tests.py --project-path examples/sample_project --run
    python scripts/create_tests.py --project-path examples/sample_project --model-name my_schema.my_model --generate
    python scripts/create_tests.py --help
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
        "--run",
        action="store_true",
        help="Run existing unit tests.",
    )
    parser.add_argument(
        "--generate",
        action="store_true",
        help="Auto-generate a test fixture for the specified model.",
    )
    parser.add_argument(
        "--model-name",
        help="Model name for test generation (required with --generate).",
    )
    parser.add_argument(
        "--patterns",
        nargs="*",
        help="Glob patterns to filter tests when running (e.g., 'test_customer*').",
    )
    parser.add_argument(
        "--verbosity",
        type=int,
        default=1,
        choices=[0, 1, 2],
        help="Test output verbosity (default: 1).",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite existing test fixtures (for --generate).",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        dest="list_tests",
        help="List existing test files.",
    )
    args = parser.parse_args()

    from src.testing.test_runner import list_tests, run_tests

    if args.list_tests:
        tests = list_tests(args.project_path)
        if tests:
            logger.info("Test files in %s:", args.project_path)
            for t in tests:
                logger.info("  - %s", t)
        else:
            logger.info("No test files found in %s", args.project_path)
        return

    if args.generate:
        if not args.model_name:
            parser.error("--model-name is required with --generate")

        from src.testing.test_runner import create_test

        path = create_test(
            project_path=args.project_path,
            model_name=args.model_name,
            overwrite=args.overwrite,
        )
        logger.info("Test fixture generated: %s", path)
        return

    if args.run or (not args.generate and not args.list_tests):
        success = run_tests(
            project_path=args.project_path,
            patterns=args.patterns,
            verbosity=args.verbosity,
        )
        sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
