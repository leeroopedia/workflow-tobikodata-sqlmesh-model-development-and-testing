# SQLMesh Model Development and Testing Workflow

> A complete, step-by-step workflow for developing SQL transformation models with SQLMesh — from initial definition through testing, validation, and production promotion.

## Overview

### What is this?

This repository provides an end-to-end workflow for building data transformation models using [SQLMesh](https://github.com/TobikoData/sqlmesh). It walks through each stage of the model development lifecycle: writing SQL models, creating unit tests, spinning up isolated development environments, validating data quality with audits, and promoting changes to production.

### Why use this?

Data engineers working with SQLMesh need a structured approach to model development that ensures correctness before changes reach production. Without a defined workflow, it's easy to skip testing, deploy untested transformations, or cause data quality regressions. This workflow codifies best practices into repeatable steps with automation scripts.

### When to use this?

Use this workflow when:
- Building a new SQL transformation model in a SQLMesh project
- Modifying an existing model and needing to validate changes
- Setting up development practices for a data engineering team
- Learning the SQLMesh model development lifecycle

**Example use cases:**
- Creating a new revenue aggregation model with incremental processing
- Adding data quality audits to an existing model before a production release
- Testing model changes in an isolated dev environment without affecting production
- Promoting validated changes from development to production safely

---

## Quick Start

### Prerequisites

- Python 3.9 - 3.12
- pip

### Installation

```bash
git clone <this-repo-url>
cd workflow-tobikodata-sqlmesh-model-development-and-testing
pip install -r requirements.txt
```

### Basic Usage

Run the full workflow end-to-end against the included sample project:

```bash
python scripts/run_workflow.py --project-path examples/sample_project
```

Or run individual steps:

```bash
# Step 1: Define a model
python scripts/define_model.py --project-path examples/sample_project --model-name my_schema.my_model

# Step 2: Create unit tests
python scripts/create_tests.py --project-path examples/sample_project --model-name my_schema.customer_revenue_by_day

# Step 3-4: Create dev environment and explore data
python scripts/dev_environment.py --project-path examples/sample_project --env-name dev

# Step 5: Run audits
python scripts/run_audits.py --project-path examples/sample_project --start 2024-01-01 --end 2024-01-07

# Step 6: Promote to production
python scripts/promote_to_prod.py --project-path examples/sample_project
```

---

## Project Structure

```
workflow-tobikodata-sqlmesh-model-development-and-testing/
├── README.md
├── requirements.txt
├── config/
│   └── default.yaml                # Default workflow configuration
├── src/
│   ├── __init__.py
│   ├── model_dev/
│   │   ├── __init__.py
│   │   └── model_builder.py        # Model definition helpers
│   ├── testing/
│   │   ├── __init__.py
│   │   └── test_runner.py          # Unit test creation and execution
│   ├── validation/
│   │   ├── __init__.py
│   │   └── data_validator.py       # Data exploration and audit execution
│   └── deployment/
│       ├── __init__.py
│       └── promoter.py             # Dev environment and production promotion
├── scripts/
│   ├── run_workflow.py             # Full workflow orchestration
│   ├── define_model.py             # Step 1: Model definition
│   ├── create_tests.py            # Step 2: Unit test creation
│   ├── dev_environment.py          # Step 3-4: Dev env + data exploration
│   ├── run_audits.py              # Step 5: Audit execution
│   └── promote_to_prod.py         # Step 6: Production promotion
├── examples/
│   └── sample_project/             # Working SQLMesh project
│       ├── config.yaml
│       ├── models/
│       │   ├── customers.sql
│       │   ├── orders.sql
│       │   └── customer_revenue_by_day.sql
│       ├── tests/
│       │   └── test_customer_revenue_by_day.yaml
│       ├── audits/
│       │   └── assert_positive_revenue.sql
│       └── seeds/
│           └── waiter_names.csv
└── .gitignore
```

**Why this structure?** The repository separates concerns by workflow stage: `src/model_dev/` handles model definitions, `src/testing/` handles test creation and execution, `src/validation/` handles data exploration and audits, and `src/deployment/` handles environment management and promotion. The `scripts/` directory provides CLI entry points for each step. The `examples/sample_project/` directory contains a complete, runnable SQLMesh project that the scripts operate on.

---

## Configuration

### Workflow Configuration (`config/default.yaml`)

| Parameter | Description | Default |
|-----------|-------------|---------|
| `project_path` | Path to SQLMesh project | `examples/sample_project` |
| `default_dialect` | SQL dialect for models | `duckdb` |
| `dev_environment` | Name for development environment | `dev` |
| `backfill_start` | Default backfill start date | `1 week ago` |
| `backfill_end` | Default backfill end date | `today` |
| `test_verbosity` | Unit test output verbosity (0-2) | `1` |
| `audit_blocking` | Whether audit failures block promotion | `true` |

### SQLMesh Project Configuration (`examples/sample_project/config.yaml`)

The sample project uses DuckDB as the default engine, which requires no external setup. See `examples/sample_project/config.yaml` for the full configuration.

---

## Detailed Usage

### Step 1: Model Definition

Create SQL model files in the `models/` directory. Each model includes a `MODEL` block and a query:

```sql
MODEL (
  name my_schema.customer_revenue_by_day,
  kind INCREMENTAL_BY_TIME_RANGE (
    time_column event_date
  ),
  cron '@daily',
  grain (customer_id, event_date),
  owner data_team
);

SELECT
  o.customer_id::INT AS customer_id,
  SUM(oi.quantity * i.price)::DOUBLE AS revenue,
  o.event_date::DATE AS event_date
FROM my_schema.orders AS o
LEFT JOIN my_schema.order_items AS oi
  ON o.id = oi.order_id AND o.event_date = oi.event_date
LEFT JOIN my_schema.items AS i
  ON oi.item_id = i.id AND oi.event_date = i.event_date
WHERE o.event_date BETWEEN @start_date AND @end_date
GROUP BY o.customer_id, o.event_date
```

**Model kinds:**
- `FULL` — Rebuilds the entire table on each run
- `INCREMENTAL_BY_TIME_RANGE` — Processes only new time intervals
- `INCREMENTAL_BY_UNIQUE_KEY` — Upserts based on a unique key
- `SCD_TYPE_2` — Slowly changing dimensions
- `VIEW` — Creates a database view
- `EMBEDDED` — Inlined into downstream models

Use the helper script to scaffold a new model:

```bash
python scripts/define_model.py \
  --project-path examples/sample_project \
  --model-name my_schema.my_model \
  --kind FULL \
  --cron '@daily'
```

### Step 2: Unit Test Creation

Unit tests are YAML files that specify mock inputs and expected outputs:

```yaml
test_customer_revenue_by_day:
  model: my_schema.customer_revenue_by_day
  inputs:
    my_schema.orders:
      - id: 1
        customer_id: 100
        event_date: 2024-01-01
    my_schema.order_items:
      - order_id: 1
        item_id: 1
        quantity: 2
        event_date: 2024-01-01
    my_schema.items:
      - id: 1
        price: 10.00
        event_date: 2024-01-01
  outputs:
    query:
      - customer_id: 100
        revenue: 20.00
        event_date: 2024-01-01
  vars:
    start: 2024-01-01
    end: 2024-01-01
```

Tests run against a local DuckDB engine for speed.

```bash
python scripts/create_tests.py \
  --project-path examples/sample_project \
  --model-name my_schema.customer_revenue_by_day
```

### Step 3-4: Development Environment and Data Exploration

Create an isolated dev environment and explore data:

```bash
# Create dev environment with limited backfill
python scripts/dev_environment.py \
  --project-path examples/sample_project \
  --env-name dev \
  --start 2024-01-01 \
  --end 2024-01-07

# Render compiled SQL
python scripts/dev_environment.py \
  --project-path examples/sample_project \
  --render my_schema.customer_revenue_by_day

# Evaluate model and view results
python scripts/dev_environment.py \
  --project-path examples/sample_project \
  --evaluate my_schema.customer_revenue_by_day \
  --start 2024-01-01 \
  --end 2024-01-07 \
  --limit 10
```

Dev environments are lightweight — unchanged models reference the same physical data as production, so only modified models are materialized.

### Step 5: Audit Execution

Run data quality audits against development data:

```bash
python scripts/run_audits.py \
  --project-path examples/sample_project \
  --start 2024-01-01 \
  --end 2024-01-07
```

SQLMesh supports built-in audits (`NOT_NULL`, `UNIQUE_VALUES`, `ACCEPTED_VALUES`) and custom SQL audits:

```sql
AUDIT (
  name assert_positive_revenue
);
SELECT *
FROM @this_model
WHERE revenue < 0;
```

A query that returns zero rows means the audit passes.

### Step 6: Production Promotion

Promote validated changes to production:

```bash
python scripts/promote_to_prod.py \
  --project-path examples/sample_project \
  --no-gaps \
  --auto-apply
```

The plan/apply workflow compares dev-tested changes against the production state, generates backfill operations, and atomically switches the virtual layer to the new data.

---

## Development

### Running Tests

```bash
pytest tests/
```

### Code Style

This project follows standard Python conventions. Use `ruff` for linting:

```bash
pip install ruff
ruff check .
```

---

## References

- [SQLMesh Documentation](https://sqlmesh.readthedocs.io/)
- [SQLMesh GitHub Repository](https://github.com/TobikoData/sqlmesh)
- [SQLMesh Model Kinds Reference](https://sqlmesh.readthedocs.io/en/stable/concepts/models/model_kinds/)
- [SQLMesh Testing Guide](https://sqlmesh.readthedocs.io/en/stable/concepts/tests/)
- [SQLMesh Audits Guide](https://sqlmesh.readthedocs.io/en/stable/concepts/audits/)

---

## License

Apache License 2.0
