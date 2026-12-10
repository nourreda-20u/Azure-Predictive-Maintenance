# Target & Split Protocol

**Status:** Approved for baseline study and model comparison (see [`docs/DECISION_LOG.md`](DECISION_LOG.md)).

## Target Definition
- **Binary label:** Any component failure (`comp1`–`comp4`) in the future interval `(T, T + 24h]` for each eligible machine-hour `T`, implemented in [`src/pm/labeling.py`](../src/pm/labeling.py).
- **Simultaneous failures:** Multiple component failures at the same `(machineID, datetime)` are treated as one positive machine-hour for row-level classification and grouped into one independent failure event for event-level evaluation.
- **Forward-horizon completeness:** Rows without a fully observed 24-hour forward horizon remain unlabeled (`NaN`) and are excluded by [`src/pm/data_loader.py`](../src/pm/data_loader.py) (2,400 tail rows in the `test` period).

## Chronological Split & Purge Policy
- **Split strategy:** Global chronological split (`70%` train / `15%` validation / `15%` test) with a **24-hour purge gap** after each cutoff, implemented in [`src/pm/preprocessing.py`](../src/pm/preprocessing.py).
- **Purge boundary:** Because the label horizon `(T, T + 24h]` is inclusive on the upper bound, timestamps exactly 24 hours after a cutoff are also purged so no training label overlaps the validation or test periods.
- **Eligible split sizes:**
  - `train`: 613,300 rows (12,543 positive, 2.05%)
  - `val`: 129,100 rows (2,148 positive, 1.66%)
  - `test`: 126,700 eligible rows (2,424 positive, 1.91%)

## Leakage & Preprocessing Controls
- Only error and maintenance records strictly before `T` (`datetime < T`) and sensor readings at or before `T` (`datetime <= T`) are used as features.
- Early rows with incomplete 24-hour *past* sensor windows are retained and handled via train-only median imputation.
- All imputation, one-hot encoding, and `StandardScaler` transformations are fitted on `train` only inside scikit-learn `Pipeline`s.
- Decision thresholds are selected exclusively on `val`; `test` is evaluated once.
