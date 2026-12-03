import copy
from pathlib import Path

import pytest
import yaml

from operator_models.common import require_runpod
from operator_models.data import acquire, classify, registry


def settings():
    require_runpod()
    return yaml.safe_load((Path(__file__).resolve().parents[1] / "configs/data.yaml").read_text())


def test_day_registry_is_disjoint_and_fixed_size():
    config = settings()
    r = registry(config)
    assert {s: len(days) for s, days in r["splits"].items()} == {"train": 50, "development": 25, "test": 20}
    for split, days in r["splits"].items():
        assert all(config["splits"][split]["start"] <= d < config["splits"][split]["end"] for d in days)
    assert len(set(d for days in r["splits"].values() for d in days)) == 95
    assert registry(config) == r


def test_test_data_is_blocked_without_protocol(tmp_path, monkeypatch):
    monkeypatch.setenv("OPERATOR_EVIDENCE", str(tmp_path / "outside_checkout"))
    with pytest.raises(RuntimeError, match="before matching protocol"):
        acquire(settings(), "test", tmp_path / "manifests")


def test_exact_mapping_does_not_invent_request_families():
    config = settings()
    assert classify({"complaint_type": "Sewer", "descriptor": "Street Flooding (SJ)"}, config) == "drainage"
    assert classify({"complaint_type": "Wood Pile Remaining", "descriptor": "Remove Debris"}, config) == "debris"
    with pytest.raises(ValueError):
        classify({"complaint_type": "Sewer", "descriptor": "Sewer Odor (SA2)"}, config)
