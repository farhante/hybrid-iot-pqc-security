"""MMS input validation tests: schema, identity, bounds and freshness."""
import pytest
from datetime import datetime, timezone, timedelta
from validation import validate

@pytest.fixture
def valid_payload():
    return {"meter_id":"METER-001","message_id":"msg-abc-001","sequence":1,
            "timestamp":datetime.now(timezone.utc).isoformat(),"active_power_kw":2.5,
            "voltage_v":230.0,"current_a":10.0,"synthetic":True}

def test_valid_payload_is_accepted(valid_payload):
    row = validate(valid_payload, "meters/METER-001/telemetry")
    assert row[0:3] == ("METER-001", "msg-abc-001", 1)
def test_topic_meter_identity_mismatch_rejected(valid_payload):
    with pytest.raises(ValueError, match="identity mismatch"): validate(valid_payload, "meters/METER-002/telemetry")
def test_non_synthetic_payload_rejected(valid_payload):
    valid_payload["synthetic"] = False
    with pytest.raises(ValueError, match="synthetic"): validate(valid_payload, "meters/METER-001/telemetry")
def test_out_of_range_voltage_rejected(valid_payload):
    valid_payload["voltage_v"] = 400
    with pytest.raises(ValueError, match="bounds"): validate(valid_payload, "meters/METER-001/telemetry")
def test_boolean_sequence_rejected(valid_payload):
    valid_payload["sequence"] = True
    with pytest.raises(ValueError, match="sequence"): validate(valid_payload, "meters/METER-001/telemetry")
def test_timestamp_must_include_timezone(valid_payload):
    valid_payload["timestamp"] = datetime.now(timezone.utc).replace(tzinfo=None).isoformat()
    with pytest.raises(ValueError, match="timezone"): validate(valid_payload, "meters/METER-001/telemetry")
def test_stale_timestamp_rejected(valid_payload):
    valid_payload["timestamp"] = (datetime.now(timezone.utc) - timedelta(minutes=10)).isoformat()
    with pytest.raises(ValueError, match="stale"): validate(valid_payload, "meters/METER-001/telemetry")
def test_future_timestamp_rejected(valid_payload):
    valid_payload["timestamp"] = (datetime.now(timezone.utc) + timedelta(minutes=2)).isoformat()
    with pytest.raises(ValueError, match="future"): validate(valid_payload, "meters/METER-001/telemetry")
