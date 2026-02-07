#!/usr/bin/env python3
"""Promote validated changes to the production environment.

Generates a production plan comparing the current project state against
production, then applies it with backfill orchestration.

Usage:
    python scripts/promote_to_prod.py --project-path examples/sample_project
    python scripts/promote_to_prod.py --project-path examples/sample_project --auto-apply --no-gaps
    python scripts/promote_to_prod.py --help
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
        "--auto-apply",
        action="store_true",
        help="Apply the plan without confirmation prompt.",
    )
    parser.add_argument(
        "--no-gaps",
        action="store_true",
        default=True,
        help="Ensure no data gaps during promotion (default: True).",
    )
    parser.add_argument(
        "--skip-tests",
        action="store_true",
        help="Skip unit tests during plan creation.",
    )
    parser.add_argument(
        "--plan-only",
        action="store_true",
        help="Only generate the plan without applying.",
    )
    parser.add_argument(
        "--cleanup-env",
        help="Invalidate a dev environment after promotion (e.g., 'dev').",
    )
    args = parser.parse_args()

    if args.plan_only:
        from src.deployment.promoter import generate_prod_plan

        generate_prod_plan(
            project_path=args.project_path,
            no_gaps=args.no_gaps,
            skip_tests=args.skip_tests,
        )
    else:
        from src.deployment.promoter import promote_to_production

        promote_to_production(
            project_path=args.project_path,
            no_gaps=args.no_gaps,
            skip_tests=args.skip_tests,
            auto_apply=args.auto_apply,
        )

    if args.cleanup_env:
        from src.deployment.promoter import invalidate_environment

        invalidate_environment(
            project_path=args.project_path,
            environment=args.cleanup_env,
            sync=True,
        )
        logger.info("Cleaned up environment: %s", args.cleanup_env)


if __name__ == "__main__":
    main()
