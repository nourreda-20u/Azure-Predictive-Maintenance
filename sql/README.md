# SQL Server Pipeline

The SQL pipeline creates a `PdM` database, loads the five source CSVs, validates integrity, adds constraints, builds point-in-time features, and exports a modeling extract.

## Execution order

1. [`01_schema.sql`](01_schema.sql) — create the database and source tables.
2. [`02_load.sql`](02_load.sql) — load the five CSV files and reconcile row counts.
3. [`03_validation.sql`](03_validation.sql) — run key, grid, referential, duplicate, and cardinality checks.
4. [`03b_constraints.sql`](03b_constraints.sql) — add primary and foreign key constraints.
5. [`04_point_in_time_features.sql`](04_point_in_time_features.sql) — create `vw_pit_features` and verify feature calculations.
6. [`05_exports.sql`](05_exports.sql) — create `source_extract_v1` and feature-lineage metadata.
7. [`export_extract.ps1`](export_extract.ps1) — export the SQL extract to CSV.

Run scripts 1–6 as SQL batch files in the documented order. Run the PowerShell exporter only after the SQL scripts succeed.

## Local configuration

Before running step 2, set the raw CSV directory in the **same SQL connection** as the loader. Use a directory readable by the SQL Server service account. For example, in SSMS run the following, then execute the contents of `02_load.sql` in that query window.

```sql
EXEC sys.sp_set_session_context @key=N'PdMRawDir', @value=N'D:\datasets\PdM\raw';
```

From PowerShell at the repository root, run `.\sql\export_extract.ps1`. It uses integrated authentication and writes directly to `data/interim/source_extract.csv`. Override the instance or destination with `-Server` and `-Out`.

## Implementation and audit status

- Implemented source schemas and bulk loading.
- Implemented primary and foreign keys.
- Implemented a complete 24-hour telemetry window and strict pre-prediction error and maintenance boundaries.
- Failure records are not used as features.
- The source extract retains 876,100 machine-hours; Python applies the approved eligibility and label policy.
- A final target label is not implemented by these scripts.

See [`docs/DATA_DICTIONARY.md`](../docs/DATA_DICTIONARY.md) and [`docs/TARGET_AND_SPLIT_SPEC.md`](../docs/TARGET_AND_SPLIT_SPEC.md) for the data model and approved target policy.
