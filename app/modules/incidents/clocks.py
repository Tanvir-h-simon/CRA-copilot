from datetime import datetime, timedelta, timezone

# EU Cyber Resilience Act, Article 14 (actively exploited vulnerabilities)
EARLY_WARNING_HOURS = 24
NOTIFICATION_HOURS = 72
FINAL_REPORT_DAYS = 14


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def as_utc(value: datetime) -> datetime:
    """Make sure a datetime has a timezone (some databases return it without one)."""
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def early_warning_deadline(aware_at: datetime) -> datetime:
    return aware_at + timedelta(hours=EARLY_WARNING_HOURS)


def notification_deadline(aware_at: datetime) -> datetime:
    return aware_at + timedelta(hours=NOTIFICATION_HOURS)


def final_report_deadline(fix_available_at: datetime) -> datetime:
    return fix_available_at + timedelta(days=FINAL_REPORT_DAYS)


def next_deadline(
    status: str,
    early_warning_due: datetime,
    notification_due: datetime,
    final_report_due: datetime | None,
) -> tuple[str | None, datetime | None]:
    """Which report is due next, based on what was already sent."""
    if status == "open":
        return "early_warning", early_warning_due
    if status == "early_warning_sent":
        return "notification", notification_due
    if status == "notification_sent":
        return "final_report", final_report_due  # None until a fix is available
    return None, None


def hours_left(due: datetime | None, now: datetime) -> float | None:
    if due is None:
        return None
    seconds = (as_utc(due) - now).total_seconds()
    return round(seconds / 3600, 1)
