"""Pure MMS payload validation helpers suitable for unit tests."""
from datetime import datetime

ALLOWED_METERS = {"METER-001", "METER-002", "METER-003"}


def validate(payload: dict, topic: str):
    """Return database row values or raise ValueError for invalid telemetry."""
    meter_id = payload.get("meter_id")
    if meter_id not in ALLOWED_METERS or topic != f"meters/{meter_id}/telemetry":
        raise ValueError("meter/topic identity mismatch")
    if payload.get("synthetic") is not True:
        raise ValueError("lab accepts synthetic telemetry only")
    message_id = payload.get("message_id")
    if not isinstance(message_id, str) or not message_id or len(message_id) > 64:
        raise ValueError("invalid message_id")
    sequence = payload.get("sequence")
    if not isinstance(sequence, int) or isinstance(sequence, bool) or sequence < 1:
        raise ValueError("invalid sequence")
    timestamp = payload.get("timestamp")
    if not isinstance(timestamp, str):
        raise ValueError("timestamp must be text")
    try:
        parsed_timestamp = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("invalid timestamp") from exc
    if parsed_timestamp.tzinfo is None:
        raise ValueError("timestamp must include timezone")

    values = (payload.get("active_power_kw"), payload.get("voltage_v"), payload.get("current_a"))
    if any(not isinstance(value, (int, float)) or isinstance(value, bool) for value in values):
        raise ValueError("telemetry values must be numeric")
    power, voltage, current = values
    if not 0 <= power <= 10 or not 180 <= voltage <= 260 or not 0 <= current <= 50:
        raise ValueError("telemetry value outside lab bounds")
    return meter_id, message_id, sequence, timestamp, power, voltage, current
