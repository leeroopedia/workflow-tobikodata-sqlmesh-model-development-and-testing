"""Data exploration and audit execution for SQLMesh models.

This module provides utilities for:
- Rendering compiled SQL (expanding macros and references)
- Evaluating models and viewing result data
- Running ad-hoc SQL queries against the project's engine
- Executing data quality audits (built-in and custom)
"""

import logging
import typing as t
from datetime import datetime

import pandas as pd

logger = logging.getLogger(__name__)


def render_model(
    project_path: str,
    model_name: str,
    start: t.Optional[str] = None,
    end: t.Optional[str] = None,
    expand: bool = False,
) -> str:
    """Render a model's SQL query with macros expanded.

    This shows the fully compiled SQL that would be executed, with all
    @start_date, @end_date, and other macro variables resolved.

    Args:
        project_path: Path to the SQLMesh project root.
        model_name: Fully qualified model name.
        start: Optional start date for time-range macro variables.
        end: Optional end date for time-range macro variables.
        expand: If True, expand upstream model references as subqueries.

    Returns:
        The rendered SQL string.

    Example:
        >>> sql = render_model(
        ...     "examples/sample_project",
        ...     "my_schema.customer_revenue_by_day",
        ...     start="2024-01-01",
        ...     end="2024-01-07"
        ... )
        >>> print(sql)
    """
    from sqlmesh.core.context import Context

    ctx = Context(paths=[project_path])
    expression = ctx.render(
        model_name,
        start=start,
        end=end,
        expand=expand,
    )
    rendered_sql = expression.sql(pretty=True)
    logger.info("Rendered SQL for %s (%d characters)", model_name, len(rendered_sql))
    return rendered_sql


def evaluate_model(
    project_path: str,
    model_name: str,
    start: str,
    end: str,
    execution_time: t.Optional[str] = None,
    limit: t.Optional[int] = None,
) -> pd.DataFrame:
    """Evaluate a model by executing its query and returning the results.

    Runs the model's query against the configured engine for a specific
    time range without any side effects (no table writes).

    Args:
        project_path: Path to the SQLMesh project root.
        model_name: Fully qualified model name.
        start: Start of the interval to evaluate (e.g., '2024-01-01').
        end: End of the interval to evaluate (e.g., '2024-01-07').
        execution_time: Reference timestamp for execution. Defaults to now.
        limit: Maximum number of rows to return.

    Returns:
        A pandas DataFrame with the query results.

    Example:
        >>> df = evaluate_model(
        ...     "examples/sample_project",
        ...     "my_schema.customer_revenue_by_day",
        ...     start="2024-01-01",
        ...     end="2024-01-07",
        ...     limit=10
        ... )
        >>> print(df.head())
    """
    from sqlmesh.core.context import Context

    ctx = Context(paths=[project_path])

    exec_time = execution_time or datetime.now().isoformat()

    logger.info(
        "Evaluating model %s for interval [%s, %s]",
        model_name, start, end,
    )
    df = ctx.evaluate(
        model_name,
        start=start,
        end=end,
        execution_time=exec_time,
        limit=limit,
    )

    logger.info("Evaluation returned %d rows", len(df))
    return df


def fetch_query(
    project_path: str,
    query: str,
) -> pd.DataFrame:
    """Execute an arbitrary SQL query against the project's engine.

    Args:
        project_path: Path to the SQLMesh project root.
        query: SQL query string.

    Returns:
        A pandas DataFrame with the query results.

    Example:
        >>> df = fetch_query(
        ...     "examples/sample_project",
        ...     "SELECT COUNT(*) AS cnt FROM my_schema.orders"
        ... )
    """
    from sqlmesh.core.context import Context

    ctx = Context(paths=[project_path])
    logger.info("Executing query: %s", query[:200])
    return ctx.fetchdf(query)


def run_audits(
    project_path: str,
    start: str,
    end: str,
    models: t.Optional[t.List[str]] = None,
    execution_time: t.Optional[str] = None,
) -> bool:
    """Run data quality audits against model data.

    Executes all configured audits (both built-in and custom SQL audits)
    for the specified time range. An audit passes when its query returns
    zero rows.

    Built-in audits include:
    - NOT_NULL: Ensures columns contain no null values
    - UNIQUE_VALUES: Ensures column values are unique
    - ACCEPTED_VALUES: Ensures column values are in an allowed set

    Custom audits are SQL files in the project's audits/ directory:
    ```sql
    AUDIT (
      name assert_positive_revenue
    );
    SELECT * FROM @this_model WHERE revenue < 0;
    ```

    Args:
        project_path: Path to the SQLMesh project root.
        start: Start of the interval to audit (e.g., '2024-01-01').
        end: End of the interval to audit (e.g., '2024-01-07').
        models: Optional list of model names to audit. Audits all if None.
        execution_time: Reference timestamp for execution. Defaults to now.

    Returns:
        True if all audits passed, False if any failed.

    Example:
        >>> passed = run_audits(
        ...     "examples/sample_project",
        ...     start="2024-01-01",
        ...     end="2024-01-07"
        ... )
        >>> print("All audits passed!" if passed else "Some audits failed.")
    """
    from sqlmesh.core.context import Context

    ctx = Context(paths=[project_path])

    model_iter = iter(models) if models else None

    logger.info("Running audits for interval [%s, %s]", start, end)
    if models:
        logger.info("Auditing models: %s", models)
    else:
        logger.info("Auditing all models")

    passed = ctx.audit(
        start=start,
        end=end,
        models=model_iter,
        execution_time=execution_time,
    )

    if passed:
        logger.info("All audits passed.")
    else:
        logger.warning("One or more audits failed.")

    return passed
