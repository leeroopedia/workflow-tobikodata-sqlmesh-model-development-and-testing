"""Utilities for creating and scaffolding SQLMesh model definitions.

This module provides helpers for generating model SQL files with the correct
MODEL block syntax and default configuration. It supports all standard model
kinds: FULL, INCREMENTAL_BY_TIME_RANGE, INCREMENTAL_BY_UNIQUE_KEY,
SCD_TYPE_2, VIEW, and EMBEDDED.
"""

import logging
import textwrap
from pathlib import Path
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)

# Standard model kind templates
MODEL_KINDS = {
    "FULL": "FULL",
    "INCREMENTAL_BY_TIME_RANGE": 'INCREMENTAL_BY_TIME_RANGE (\n    time_column {time_column}\n  )',
    "INCREMENTAL_BY_UNIQUE_KEY": 'INCREMENTAL_BY_UNIQUE_KEY (\n    unique_key {unique_key}\n  )',
    "SCD_TYPE_2": 'SCD_TYPE_2 (\n    unique_key {unique_key}\n  )',
    "VIEW": "VIEW",
    "EMBEDDED": "EMBEDDED",
}


def build_model_block(
    name: str,
    kind: str = "FULL",
    cron: str = "@daily",
    grain: Optional[List[str]] = None,
    owner: Optional[str] = None,
    dialect: Optional[str] = None,
    description: Optional[str] = None,
    tags: Optional[List[str]] = None,
    time_column: str = "event_date",
    unique_key: Optional[List[str]] = None,
) -> str:
    """Build a MODEL block string for a SQLMesh SQL model.

    Args:
        name: Fully qualified model name (e.g., 'my_schema.my_model').
        kind: Model kind name. One of FULL, INCREMENTAL_BY_TIME_RANGE,
              INCREMENTAL_BY_UNIQUE_KEY, SCD_TYPE_2, VIEW, EMBEDDED.
        cron: Cron schedule expression.
        grain: List of grain columns for uniqueness.
        owner: Model owner identifier.
        dialect: SQL dialect override.
        description: Human-readable model description.
        tags: List of tags for categorization.
        time_column: Time column name (for incremental models).
        unique_key: Unique key columns (for unique-key and SCD models).

    Returns:
        A string containing the formatted MODEL(...) block.

    Raises:
        ValueError: If the kind is not recognized.
    """
    kind_upper = kind.upper().replace("-", "_").replace(" ", "_")
    if kind_upper not in MODEL_KINDS:
        raise ValueError(
            f"Unknown model kind: {kind}. "
            f"Valid kinds: {', '.join(MODEL_KINDS.keys())}"
        )

    kind_template = MODEL_KINDS[kind_upper]
    kind_str = kind_template.format(
        time_column=time_column,
        unique_key=", ".join(unique_key) if unique_key else "id",
    )

    lines = [
        f"  name {name},",
        f"  kind {kind_str},",
        f"  cron '{cron}',",
    ]

    if grain:
        grain_str = ", ".join(grain)
        if len(grain) > 1:
            lines.append(f"  grain ({grain_str}),")
        else:
            lines.append(f"  grain {grain_str},")

    if owner:
        lines.append(f"  owner {owner},")

    if dialect:
        lines.append(f"  dialect {dialect},")

    if description:
        lines.append(f"  description '{description}',")

    if tags:
        tags_str = ", ".join(tags)
        lines.append(f"  tags ({tags_str}),")

    block = "MODEL (\n" + "\n".join(lines) + "\n);"
    return block


def scaffold_model_file(
    project_path: Path,
    model_name: str,
    kind: str = "FULL",
    cron: str = "@daily",
    grain: Optional[List[str]] = None,
    owner: Optional[str] = None,
    dialect: Optional[str] = None,
    description: Optional[str] = None,
) -> Path:
    """Create a new model SQL file with a template MODEL block and placeholder query.

    Args:
        project_path: Root path of the SQLMesh project.
        model_name: Fully qualified model name (e.g., 'my_schema.my_model').
        kind: Model kind name.
        cron: Cron schedule expression.
        grain: List of grain columns.
        owner: Model owner identifier.
        dialect: SQL dialect override.
        description: Human-readable model description.

    Returns:
        Path to the created model file.
    """
    models_dir = project_path / "models"
    models_dir.mkdir(parents=True, exist_ok=True)

    # Derive filename from model name (take the last part)
    parts = model_name.split(".")
    filename = parts[-1] + ".sql"
    file_path = models_dir / filename

    if file_path.exists():
        logger.warning("Model file already exists: %s", file_path)
        return file_path

    time_column = "event_date"
    model_block = build_model_block(
        name=model_name,
        kind=kind,
        cron=cron,
        grain=grain,
        owner=owner,
        dialect=dialect,
        description=description,
        time_column=time_column,
    )

    # Generate a placeholder query based on kind
    if kind.upper() in ("INCREMENTAL_BY_TIME_RANGE",):
        query = textwrap.dedent(f"""\

            SELECT
              -- Add your columns here
              1 AS id,
              CURRENT_DATE AS {time_column}
            WHERE
              {time_column} BETWEEN @start_date AND @end_date
        """).rstrip()
    else:
        query = textwrap.dedent("""\

            SELECT
              -- Add your columns here
              1 AS id
        """).rstrip()

    content = model_block + "\n" + query + "\n"
    file_path.write_text(content)
    logger.info("Created model file: %s", file_path)
    return file_path


def list_models(project_path: Path) -> List[Dict[str, str]]:
    """List all model files in a SQLMesh project.

    Args:
        project_path: Root path of the SQLMesh project.

    Returns:
        List of dicts with 'name' and 'path' keys for each model file.
    """
    models_dir = project_path / "models"
    if not models_dir.exists():
        return []

    results = []
    for model_file in sorted(models_dir.glob("**/*.sql")):
        results.append({
            "name": model_file.stem,
            "path": str(model_file.relative_to(project_path)),
        })
    return results
