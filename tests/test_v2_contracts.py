from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml
from sklearn.dummy import DummyClassifier

from pm.data_loader import (
    FEATURE_COLUMNS,
    validate_chronological_splits,
    validate_feature_schema,
)
from pm.trainer import load_artifact, predict_with_artifact, save_artifact


def test_feature_schema_rejects_missing_and_forbidden():
    valid_df = pd.DataFrame(columns=FEATURE_COLUMNS)
    validate_feature_schema(valid_df)

    with pytest.raises(ValueError, match="Missing required feature columns"):
        validate_feature_schema(pd.DataFrame(columns=["volt", "rotate"]))

    with pytest.raises(ValueError, match="Forbidden columns"):
        validate_feature_schema(
            pd.DataFrame(columns=[*FEATURE_COLUMNS, "target"]),
            feature_cols=(*FEATURE_COLUMNS, "target"),
        )


def test_chronological_splits_require_24h_purge_gap():
    train = pd.DataFrame({"prediction_time": pd.date_range("2015-01-01", periods=10, freq="h")})
    bad_val = pd.DataFrame({"prediction_time": pd.date_range("2015-01-01 12:00", periods=5, freq="h")})
    test = pd.DataFrame({"prediction_time": pd.date_range("2015-01-05", periods=5, freq="h")})

    with pytest.raises(ValueError, match="at least 24h after train"):
        validate_chronological_splits(train, bad_val, test, min_gap_hours=24)

    good_val = pd.DataFrame({"prediction_time": pd.date_range("2015-01-03", periods=5, freq="h")})
    validate_chronological_splits(train, good_val, test, min_gap_hours=24)


def test_yaml_configs_contain_actual_trial_lists():
    tree_cfg = yaml.safe_load(Path("configs/tree_search.yaml").read_text(encoding="utf-8"))
    svm_cfg = yaml.safe_load(Path("configs/svm_search.yaml").read_text(encoding="utf-8"))

    assert len(tree_cfg["decision_tree"]["trials"]) == 7
    assert len(tree_cfg["random_forest"]["trials"]) == 3
    assert len(svm_cfg["linear_svm"]["trials"]) == 4
    assert len(svm_cfg["rbf_nystroem_svm"]["trials"]) == 4


def test_artifact_save_load_and_predict_roundtrip(tmp_path):
    X = pd.DataFrame({"f1": [0.0, 1.0, 0.0, 1.0], "f2": [1.0, 2.0, 3.0, 4.0]})
    y = np.array([0, 1, 0, 1])
    model = DummyClassifier(strategy="prior").fit(X, y)

    model_path = tmp_path / "demo.joblib"
    save_artifact(model, model_path, feature_cols=["f1", "f2"], threshold=0.4, model_version="v2-test")
    loaded_model, meta = load_artifact(model_path)

    assert meta["threshold"] == 0.4
    assert meta["feature_cols"] == ["f1", "f2"]
    scores, alerts = predict_with_artifact(loaded_model, meta, X)
    assert np.allclose(scores, 0.5)
    assert alerts.tolist() == [1, 1, 1, 1]
