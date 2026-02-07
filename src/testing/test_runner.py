"""Unit test creation and execution for SQLMesh models.

This module wraps SQLMesh's testing framework to provide:
- Test creation via `Context.create_test` (auto-generating fixtures from live data)
- Test execution via `Context.test` (running YAML-based unit tests)
- Test result reporting with pass/fail counts

Tests are YAML files that specify mock input data for upstream models and
expected output data. They execute against a local DuckDB engine for speed.
"""

import logging
import sys
import typing as t
from pathlib import Path

logger = logging.getLogger(__name__)


def run_tests(
    project_path: str,
    patterns: t.Optional[t.List[str]] = None,
    verbosity: int = 1,
    preserve_fixtures: bool = False,
) -> bool:
    """Run unit tests for a SQLMesh project.

    Discovers YAML test files in the project's tests/ directory and executes
    them against a local DuckDB engine. Each test specifies mock input data
    and expected output for a target model.

    Args:
        project_path: Path to the SQLMesh project root.
        patterns: Optional glob patterns to filter tests (e.g., ['test_customer*']).
        verbosity: Output verbosity level (0=quiet, 1=default, 2=verbose).
        preserve_fixtures: If True, retain test tables after execution for debugging.

    Returns:
        True if all tests passed, False otherwise.

    Example:
        >>> success = run_tests("examples/sample_project")
        >>> print("Tests passed!" if success else "Tests failed!")
    """
    from sqlmesh.core.context import Context

    logger.info("Loading SQLMesh project from: %s", project_path)
    ctx = Context(paths=[project_path])

    logger.info("Running unit tests...")
    result = ctx.test(
        match_patterns=patterns,
        verbosity=verbosity,
        preserve_fixtures=preserve_fixtures,
        stream=sys.stdout,
    )

    total = result.testsRun
    failures = len(result.failures)
    errors = len(result.errors)
    passed = total - failures - errors

    logger.info(
        "Test results: %d passed, %d failed, %d errors (out of %d)",
        passed, failures, errors, total,
    )

    if result.failures:
        logger.warning("Failed tests:")
        for test_case, traceback in result.failures:
            logger.warning("  - %s", test_case)

    if result.errors:
        logger.error("Test errors:")
        for test_case, traceback in result.errors:
            logger.error("  - %s: %s", test_case, traceback)

    return result.wasSuccessful()


def create_test(
    project_path: str,
    model_name: str,
    input_queries: t.Optional[t.Dict[str, str]] = None,
    overwrite: bool = False,
    test_name: t.Optional[str] = None,
    include_ctes: bool = False,
) -> Path:
    """Auto-generate a unit test fixture for a model from live data.

    Queries the configured engine to capture sample data from upstream models,
    runs the target model's query, and writes a YAML test fixture with the
    input/output pairs.

    Args:
        project_path: Path to the SQLMesh project root.
        model_name: Fully qualified model name to generate a test for.
        input_queries: Mapping of upstream model names to SQL queries that
            produce the mock input data. If None, uses SELECT * with a LIMIT.
        overwrite: If True, overwrite existing test fixtures.
        test_name: Custom test name. Defaults to 'test_{model_view_name}'.
        include_ctes: If True, also generate fixtures for intermediate CTEs.

    Returns:
        Path to the generated test YAML file.

    Example:
        >>> path = create_test(
        ...     "examples/sample_project",
        ...     "my_schema.customer_revenue_by_day",
        ...     input_queries={
        ...         "my_schema.orders": "SELECT * FROM my_schema.orders LIMIT 10"
        ...     }
        ... )
    """
    from sqlmesh.core.context import Context

    logger.info("Loading SQLMesh project from: %s", project_path)
    ctx = Context(paths=[project_path])

    model = ctx.get_model(model_name, raise_if_missing=True)
    project = Path(project_path)

    if input_queries is None:
        # Build default queries for upstream dependencies
        input_queries = {}
        upstream = ctx.dag.upstream(model.fqn)
        for dep_fqn in upstream:
            dep_model = ctx.get_model(dep_fqn)
            if dep_model is not None:
                input_queries[dep_fqn] = f"SELECT * FROM {dep_fqn} LIMIT 10"

    logger.info("Generating test for model: %s", model_name)
    logger.info("Input models: %s", list(input_queries.keys()))

    from sqlmesh.core.test.definition import generate_test

    generate_test(
        model=model,
        input_queries=input_queries,
        models=ctx._models,
        engine_adapter=ctx._get_engine_adapter(),
        test_engine_adapter=ctx._test_engine_adapter,
        project_path=project,
        overwrite=overwrite,
        name=test_name,
        include_ctes=include_ctes,
    )

    # Determine the output path
    test_file_name = test_name or f"test_{model.view_name}"
    test_path = project / "tests" / f"{test_file_name}.yaml"
    logger.info("Test fixture written to: %s", test_path)
    return test_path


def list_tests(project_path: str) -> t.List[str]:
    """List all test YAML files in a SQLMesh project.

    Args:
        project_path: Path to the SQLMesh project root.

    Returns:
        List of test file paths relative to the project root.
    """
    tests_dir = Path(project_path) / "tests"
    if not tests_dir.exists():
        return []

    return [
        str(f.relative_to(project_path))
        for f in sorted(tests_dir.glob("**/*.yaml"))
    ] + [
        str(f.relative_to(project_path))
        for f in sorted(tests_dir.glob("**/*.yml"))
    ]
