from datetime import datetime
from zoneinfo import ZoneInfo

from voiceguard.models import Finding


def check_time_window(call, cfg):
    tz = ZoneInfo(cfg["timezone"])
    try:
        ts = datetime.fromisoformat(call.start_ts)
    except (ValueError, TypeError):
        return Finding("R01", "critical", -1, "rule", "invalid timestamp, cannot verify call window")
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=tz)
    local = ts.astimezone(tz)
    if cfg["start_hour"] <= local.hour < cfg["end_hour"]:
        return None
    return Finding("R01", "critical", -1, "rule", f"call at {local:%H:%M} outside allowed hours")