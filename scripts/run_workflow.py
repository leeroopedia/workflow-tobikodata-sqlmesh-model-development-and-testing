#!/usr/bin/env python3
"""Run the full SQLMesh model development and testing workflow.

Orchestrates all six steps of the model development lifecycle:
1. Model definition (scaffolding or listing existing models)
2. Unit test execution
3. Development environment creation
4. Data exploration and validation
5. Audit execution
6. Production promotion

Usage:
    python scripts/run_workflow.py --project-path examples/sample_project
    python scripts/run_workflow.py --project-path examples/sample_project --skip-tests
    python scripts/run_workflow.py --help
"""

import argparse
import logging
import sys
from pathlib import Path

# Add project root to path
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
        default="1 week ago",
        help="Backfill start date (default: '1 week ago').",
    )
    parser.add_argument(
        "--end",
        default="today",
        help="Backfill end date (default: 'today').",
    )
    parser.add_argument(
        "--skip-tests",
        action="store_true",
        help="Skip unit test execution.",
    )
    parser.add_argument(
        "--skip-audits",
        action="store_true",
        help="Skip audit execution.",
    )
    parser.add_argument(
        "--auto-apply",
        action="store_true",
        help="Auto-apply plans without confirmation.",
    )
    parser.add_argument(
        "--promote",
        action="store_true",
        help="Also promote to production after dev validation.",
    )
    args = parser.parse_args()

    project_path = args.project_path

    # Step 1: List existing models
    logger.info("=" * 60)
    logger.info("Step 1: Model Definition")
    logger.info("=" * 60)
    from src.model_dev.model_builder import list_models

    models = list_models(Path(project_path))
    logger.info("Found %d model(s) in project:", len(models))
    for m in models:
        logger.info("  - %s (%s)", m["name"], m["path"])

    # Step 2: Run unit tests
    if not args.skip_tests:
        logger.info("=" * 60)
        logger.info("Step 2: Unit Test Execution")
        logger.info("=" * 60)
        from src.testing.test_runner import run_tests

        tests_passed = run_tests(project_path)
        if not tests_passed:
            logger.error("Unit tests failed. Fix failures before proceeding.")
            sys.exit(1)
        logger.info("All unit tests passed.")
    else:
        logger.info("Skipping unit tests (--skip-tests).")

    # Step 3: Create development environment
    logger.info("=" * 60)
    logger.info("Step 3: Development Environment Creation")
    logger.info("=" * 60)
    from src.deployment.promoter import create_dev_environment

    create_dev_environment(
        project_path=project_path,
        environment=args.env_name,
        start=args.start,
        end=args.end,
        skip_tests=True,  # Already ran in step 2
        auto_apply=True,
    )

    # Step 4: Data exploration
    logger.info("=" * 60)
    logger.info("Step 4: Data Exploration and Validation")
    logger.info("=" * 60)
    from src.validation.data_validator import render_model

    if models:
        first_model_name = models[0]["name"]
        logger.info("Rendering SQL for first model: %s", first_model_name)
        try:
            sql = render_model(project_path, first_model_name)
            logger.info("Rendered SQL:\n%s", sql[:500])
        except Exception as e:
            logger.warning("Could not render model %s: %s", first_model_name, e)

    # Step 5: Run audits
    if not args.skip_audits:
        logger.info("=" * 60)
        logger.info("Step 5: Audit Execution")
        logger.info("=" * 60)
        from src.validation.data_validator import run_audits

        try:
            audits_passed = run_audits(
                project_path=project_path,
                start=args.start,
                end=args.end,
            )
            if not audits_passed:
                logger.warning("Some audits failed. Review before promoting.")
        except Exception as e:
            logger.warning("Audit execution encountered an error: %s", e)
    else:
        logger.info("Skipping audits (--skip-audits).")

    # Step 6: Production promotion (optional)
    if args.promote:
        logger.info("=" * 60)
        logger.info("Step 6: Production Promotion")
        logger.info("=" * 60)
        from src.deployment.promoter import promote_to_production

        promote_to_production(
            project_path=project_path,
            auto_apply=args.auto_apply,
        )
    else:
        logger.info("=" * 60)
        logger.info("Workflow complete. Use --promote to deploy to production.")
        logger.info("=" * 60)


if __name__ == "__main__":
    main()
