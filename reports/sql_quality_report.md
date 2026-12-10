# SQL Quality Report

Project: Azure Predictive Maintenance. Source: Kaggle "Microsoft Azure Predictive Maintenance" (Version 3). Figures below come from profiling the five CSV files and from the SQL scripts run on `PdM`.

## 1. Row counts: source files vs SQL tables

| Table | CSV rows | SQL rows | Status |
|---|---|---|---|
| PdM_machines | 100 | 100 | OK |
| PdM_telemetry | 876,100 | 876,100 | OK |
| PdM_errors | 3,919 | 3,919 | OK |
| PdM_maint | 3,286 | 3,286 | OK |
| PdM_failures | 761 | 761 | OK |

## 2. Missingness and duplicates

- No NULLs in any column of any table.
- No fully duplicated rows in any table.
- Telemetry: no duplicate `(machineID, datetime)` keys; every machine has exactly 8,761 hourly rows (complete grid, no gaps).
- Primary keys were created successfully on all five tables, which confirms uniqueness at the documented grain.

## 3. Cardinality: events sharing a machine-hour

| Table | Rows | Rows sharing a machine-hour with another row |
|---|---|---|
| errors | 3,919 | 303 |
| maint | 3,286 | 758 |
| failures | 761 | 42 |

Several events can occur in the same machine-hour, so the event type is part of each event table's key, and events are aggregated before joining to telemetry.

## 4. Referential integrity and coverage

- No orphan `machineID` in any table; foreign keys to `PdM_machines` were created successfully.
- All errors and failures fall on timestamps present in the telemetry grid.
- Telemetry covers all 100 machines. Failures cover 98 machines; machines 6 and 77 have none. Failures per machine range from 2 to 19.

## 5. Value ranges (no cleaning applied)

| Sensor | Min | Max |
|---|---|---|
| volt | 97.33 | 255.12 |
| rotate | 138.43 | 695.02 |
| pressure | 51.24 | 185.95 |
| vibration | 14.88 | 76.79 |

No sensor value is zero or negative. Some maxima sit far above the upper quartile (for example pressure: 185.95 against a 75th percentile of 107.56). Raw values were left untouched; treating them is a decision for the EDA role.

## 6. Observations for the team

- 400 maintenance rows predate the first telemetry hour; this history is usable for "hours since maintenance".
- Failures and maintenance often share a timestamp: joining failures to maintenance on machine and hour returns 1,104 rows from 761 failures.
- 43 failures occur within 24 hours of the previous failure on the same machine; 42 of those are simultaneous failures of different components.
- The last 24 hours of telemetry cannot receive a 24-hour label, and the last recorded failure is 2015-12-31 06:00.

## 7. Extract checks (`source_extract_v1`)

| Check | Result |
|---|---|
| Rows | 876,100 (equals telemetry rows) |
| Rows with a full 24h window | 873,800 (first 23 hours of each of 100 machines excluded) |
| Orphan machineIDs | 0 |
| First / last prediction time | 2015-01-01 06:00 / 2016-01-01 06:00 |
| Grain: duplicated `(machineID, prediction_time)` | 0 |
| Features re-computed with explicit time ranges (machines 1 to 3) | 26,214 rows checked, 0 mismatches |

## 8. Resolved policy and remaining domain notes

1. **Label policy and horizon (Resolved):** Approved for baseline study as any component failure within `(T, T+24h]` ([`docs/TARGET_AND_SPLIT_SPEC.md`](../docs/TARGET_AND_SPLIT_SPEC.md), [`docs/DECISION_LOG.md`](../docs/DECISION_LOG.md)).
2. **Eligible rows (Resolved):** Early rows with incomplete 24h past windows (`has_full_window = 0`) are retained and handled by train-only median imputation; the 2,400 unlabeled final-24h tail rows are excluded in [`src/pm/data_loader.py`](../src/pm/data_loader.py).
3. **Strict `< T` boundary (Resolved):** Confirmed for error counts and maintenance history to avoid same-hour leakage.
4. **Simultaneous failures (Resolved):** Mapped to one positive machine-hour for row-level classification and grouped into one independent failure event for event-level evaluation.
5. **Unresolved domain metadata:** Sensor units, time zone, and the meaning of `age` are not stated in the synthetic source files.

## 9. Reproducing the audit

The five source CSV checksums are recorded in the [dataset instructions](../data/README.md). Compare the local inputs against those values before loading.

The independent rerun is pending. On a fresh database follow the [SQL execution order](../sql/README.md), save the actual results of `03_validation.sql`, compare row and key counts with sections 1 and 7, and record the SHA-256 printed by the exporter alongside those results.
