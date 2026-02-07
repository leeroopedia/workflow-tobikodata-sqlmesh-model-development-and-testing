"""Development environment management and production promotion.

This module wraps SQLMesh's plan/apply workflow to provide:
- Development environment creation (isolated from production)
- Plan generation with change detection
- Production promotion with backfill orchestration
"""

import logging
import typing as t

logger = logging.getLogger(__name__)


def create_dev_environment(
    project_path: str,
    environment: str = "dev",
    start: t.Optional[str] = None,
    end: t.Optional[str] = None,
    create_from: t.Optional[str] = None,
    skip_tests: bool = False,
    auto_apply: bool = True,
) -> None:
    """Create an isolated development environment.

    Creates a virtual environment where only changed models are physically
    materialized. Unchanged models reference the same data as the source
    environment (production by default), making dev environments lightweight.

    Args:
        project_path: Path to the SQLMesh project root.
        environment: Name for the dev environment (e.g., 'dev', 'feature_xyz').
        start: Optional start date for limiting the backfill range.
        end: Optional end date for limiting the backfill range.
        create_from: Source environment to clone from. Defaults to 'prod'.
        skip_tests: If True, skip running unit tests during plan creation.
        auto_apply: If True, automatically apply the plan without confirmation.

    Example:
        >>> create_dev_environment(
        ...     "examples/sample_project",
        ...     environment="dev",
        ...     start="2024-01-01",
        ...     end="2024-01-07"
        ... )
    """
    from sqlmesh.core.context import Context

    ctx = Context(paths=[project_path])

    logger.info("Creating development environment: %s", environment)
    if start and end:
        logger.info("Backfill range: [%s, %s]", start, end)

    plan = ctx.plan(
        environment=environment,
        start=start,
        end=end,
        create_from=create_from,
        skip_tests=skip_tests,
        no_prompts=auto_apply,
    )

    if auto_apply:
        logger.info("Applying plan to environment: %s", environment)
        ctx.apply(plan)
        logger.info("Development environment '%s' is ready.", environment)
    else:
        logger.info("Plan created. Review and apply manually.")


def generate_prod_plan(
    project_path: str,
    no_gaps: bool = True,
    skip_tests: bool = False,
) -> None:
    """Generate a production deployment plan.

    Compares the current project state against production and generates
    a plan showing what changes would be applied, including backfill
    operations and change categorization.

    Args:
        project_path: Path to the SQLMesh project root.
        no_gaps: If True, ensure no data gaps in production.
        skip_tests: If True, skip running unit tests during plan creation.

    Example:
        >>> generate_prod_plan("examples/sample_project")
    """
    from sqlmesh.core.context import Context

    ctx = Context(paths=[project_path])

    logger.info("Generating production plan...")
    plan = ctx.plan(
        environment=None,  # None targets production
        no_gaps=no_gaps,
        skip_tests=skip_tests,
        no_prompts=True,
    )

    logger.info("Production plan generated.")
    logger.info("  Added models: %d", len(plan.added))
    logger.info("  Modified models: %d", len(plan.modified_snapshots))
    logger.info("  Removed models: %d", len(plan.removed))


def promote_to_production(
    project_path: str,
    no_gaps: bool = True,
    skip_tests: bool = False,
    auto_apply: bool = False,
) -> None:
    """Promote validated changes to the production environment.

    Generates a production plan and applies it. The plan compares
    dev-tested changes against the production state, generates backfill
    operations, and atomically switches the virtual layer to new data.

    Args:
        project_path: Path to the SQLMesh project root.
        no_gaps: If True, ensure no data gaps during promotion.
        skip_tests: If True, skip unit tests during plan creation.
        auto_apply: If True, apply without confirmation prompt.

    Example:
        >>> promote_to_production(
        ...     "examples/sample_project",
        ...     auto_apply=True
        ... )
    """
    from sqlmesh.core.context import Context

    ctx = Context(paths=[project_path])

    logger.info("Creating production plan...")
    plan = ctx.plan(
        environment=None,  # None targets production
        no_gaps=no_gaps,
        skip_tests=skip_tests,
        no_prompts=auto_apply,
    )

    if auto_apply:
        logger.info("Applying production plan...")
        ctx.apply(plan)
        logger.info("Production promotion complete.")
    else:
        logger.info(
            "Production plan generated. Review changes and apply manually."
        )


def invalidate_environment(
    project_path: str,
    environment: str,
    sync: bool = False,
) -> None:
    """Invalidate and optionally clean up a development environment.

    Marks the environment for deletion. If sync=True, blocks until the
    environment's views and schemas are fully cleaned up.

    Args:
        project_path: Path to the SQLMesh project root.
        environment: Name of the environment to invalidate.
        sync: If True, wait for cleanup to complete.

    Example:
        >>> invalidate_environment(
        ...     "examples/sample_project",
        ...     environment="dev",
        ...     sync=True
        ... )
    """
    from sqlmesh.core.context import Context

    ctx = Context(paths=[project_path])

    logger.info("Invalidating environment: %s (sync=%s)", environment, sync)
    ctx.invalidate_environment(name=environment, sync=sync)
    logger.info("Environment '%s' invalidated.", environment)
