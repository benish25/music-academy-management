from datetime import date, datetime
from zoneinfo import ZoneInfo

from app.core.config import settings

ACADEMY_TZ = ZoneInfo(settings.TIMEZONE)


def now_ist() -> datetime:
    """Return current timezone-aware datetime in Asia/Kolkata."""
    return datetime.now(ACADEMY_TZ)


def today_ist() -> date:
    """Return current calendar date in Asia/Kolkata."""
    return now_ist().date()


def to_ist(dt: datetime | None) -> datetime | None:
    """Convert any aware datetime to Asia/Kolkata."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=ACADEMY_TZ)
    return dt.astimezone(ACADEMY_TZ)
