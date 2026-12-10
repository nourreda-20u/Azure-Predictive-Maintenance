# Data Dictionary

This document describes the SQL Server implementation of the Microsoft Azure Predictive Maintenance dataset.

**Source:** Kaggle *Microsoft Azure Predictive Maintenance* dataset, Version 3.
**Database:** `PdM` on SQL Server Express.
**Audit status:** Implemented and validated for the source tables and point-in-time extract.

The source dataset is synthetic. Sensor units and the meaning of `age` are not stated by the source and are not assumed here.

## Table grains

| Table | One row represents | Primary key |
|---|---|---|
| `PdM_machines` | One machine | `machineID` |
| `PdM_telemetry` | One machine at one hourly timestamp | `(machineID, datetime)` |
| `PdM_errors` | One error event of a type on a machine at an hour | `(machineID, datetime, errorID)` |
| `PdM_maint` | One component maintenance event on a machine at an hour | `(machineID, datetime, comp)` |
| `PdM_failures` | One component failure event on a machine at an hour | `(machineID, datetime, failure)` |
| `source_extract_v1` | One machine at one prediction hour | `(machineID, prediction_time)` |

Several event rows can share the same `(machineID, datetime)`. Event type is therefore part of each event-table key. Do not join an event table directly to telemetry on `machineID` alone or on `(machineID, datetime)` without aggregation.

## Source columns

| Table | Column | SQL type | Definition |
|---|---|---|---|
| All | `machineID` | `SMALLINT` | Machine identifier, range 1–100 |
| `PdM_machines` | `model` | `VARCHAR(10)` | Machine model, `model1`–`model4` |
| `PdM_machines` | `age` | `SMALLINT` | Source age value, range 0–20 |
| Telemetry, errors, maintenance, failures | `datetime` | `DATETIME2(0)` | Event or reading hour at exact-hour resolution |
| `PdM_telemetry` | `volt`, `rotate`, `pressure`, `vibration` | `FLOAT` | Hourly sensor readings; source units are unspecified |
| `PdM_errors` | `errorID` | `VARCHAR(10)` | Non-failure error code, `error1`–`error5` |
| `PdM_maint` | `comp` | `VARCHAR(10)` | Maintained component, `comp1`–`comp4` |
| `PdM_failures` | `failure` | `VARCHAR(10)` | Failed component, `comp1`–`comp4` |

All implemented source columns are `NOT NULL`. The scripts do not remove, cap, or impute source values.

## Relationships

- All event and telemetry tables reference `PdM_machines.machineID`.
- Primary and foreign key constraints are applied by [`sql/03b_constraints.sql`](../sql/03b_constraints.sql).
- Telemetry is a complete grid for 100 machines and 8,761 hourly timestamps from 2015-01-01 06:00 through 2016-01-01 06:00.
- Error and failure timestamps checked successfully against the telemetry hourly grid.
- Maintenance has 400 rows before the first telemetry timestamp. Those earlier rows are usable historical maintenance state.

## Point-in-time extract

`source_extract_v1` is built by [`sql/04_point_in_time_features.sql`](../sql/04_point_in_time_features.sql) and [`sql/05_exports.sql`](../sql/05_exports.sql). It retains all 876,100 telemetry rows, with 873,800 rows marked as having a complete 24-hour telemetry window.

| Feature | Source | Availability rule | Definition |
|---|---|---|---|
| `machineID`, `prediction_time` | Telemetry | Key | Machine and prediction timestamp `T` |
| `model`, `age` | Machines | Static | Machine attributes |
| `volt`, `rotate`, `pressure`, `vibration` | Telemetry | `datetime <= T` | Reading at hour `T` |
| `n_obs_24h`, `has_full_window` | Telemetry | `datetime <= T` | Count of readings in `T-23h..T`; full window when count is 24 |
| `<sensor>_mean/std/min/max_24h` | Telemetry | `datetime <= T` | Mean, sample standard deviation, minimum, and maximum over `T-23h..T` |
| `<sensor>_lag1h` | Telemetry | `datetime <= T` | Sensor reading one hour before `T` |
| `error1_count_24h`–`error5_count_24h` | Errors | `datetime < T` | Counts of each error in `[T-24h, T)` |
| `hours_since_maint_comp1`–`comp4` | Maintenance | `datetime < T` | Hours since the latest known maintenance before `T`; `NULL` if none exists |

Sensor windows use the complete hourly telemetry grid verified by the data audit. Error and maintenance boundaries are strict (`< T`) because source timestamps are rounded to the hour. Failures are not used as features.

## Source quality audit

The SQL audit confirmed:

- Raw row counts match the loaded SQL tables.
- No NULLs or fully duplicated source rows.
- No duplicate telemetry `(machineID, datetime)` keys and no missing hourly telemetry rows.
- No orphan machine references.
- All error and failure events correspond to a telemetry machine-hour.
- No sensor values are zero or negative.
- 400 maintenance rows predate the telemetry start.
- `source_extract_v1` has 876,100 rows, 873,800 complete-window rows, and no duplicate keys or orphan machines.

See [`sql/03_validation.sql`](../sql/03_validation.sql) for the executable checks and the [SQL report](../reports/sql_quality_report.md) for the recorded findings.
