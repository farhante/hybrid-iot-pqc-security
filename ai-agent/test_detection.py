import pytest

from detection import analyze_reading, fit_model, make_baseline


@pytest.fixture(scope="module")
def model():
    return fit_model(sample_count=1500, random_state=7)


def normal_reading():
    return {
        "active_power_kw": 2.3,
        "voltage_v": 230.0,
        "current_a": 9.5,
    }


def test_baseline_is_repeatable_and_has_expected_shape():
    a = make_baseline(sample_count=20, random_state=11)
    b = make_baseline(sample_count=20, random_state=11)
    assert a.shape == (20, 3)
    assert (a == b).all()


def test_typical_reading_not_flagged_by_rules(model):
    result = analyze_reading(normal_reading(), model)
    assert result["rule_reasons"] == []
    assert result["synthetic"] is True


def test_voltage_outside_baseline_is_flagged(model):
    reading = normal_reading()
    reading["voltage_v"] = 250.0
    result = analyze_reading(reading, model)
    assert result["is_anomaly"] is True
    assert "voltage_outside_synthetic_baseline" in result["rule_reasons"]


def test_non_numeric_and_out_of_bounds_rejected(model):
    reading = normal_reading()
    reading["active_power_kw"] = "high"
    with pytest.raises(ValueError, match="numeric"):
        analyze_reading(reading, model)
    reading["active_power_kw"] = 12
    with pytest.raises(ValueError, match="broad lab bounds"):
        analyze_reading(reading, model)
