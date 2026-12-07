from datetime import datetime, timezone
from zoneinfo import ZoneInfo


def today_iso(tz: str | None = None) -> str:
    """Today's date as YYYY-MM-DD in `tz` (default: APP_TZ env, else UTC)."""
    zone = tz or os.environ.get("APP_TZ", "UTC")
    return datetime.now(ZoneInfo(zone)).strftime("%Y-%m-%d")


def utc_now() -> datetime:
    """Aware UTC "now" — store this, never naive datetime.now()."""
    return datetime.now(timezone.utc)


def as_utc(value: datetime) -> datetime:
    """Normalise a datetime read back from BSON (motor returns naive datetimes)."""
    return value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)
