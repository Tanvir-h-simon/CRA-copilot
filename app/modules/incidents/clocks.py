from datetime import UTC, datetime, timedelta

# Regulation (EU) 2024/2847, Article 14
EARLY_WARNING_HOURS = 24
NOTIFICATION_HOURS = 72
FINAL_REPORT_DAYS = 14


def utc_now() -> datetime:
    return datetime.now(UTC)


def as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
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
    """Return the next report and its deadline for an incident status."""
    if status == "open":
        return "early_warning", early_warning_due
    if status == "early_warning_sent":
        return "notification", notification_due
    if status == "notification_sent":
        # final_report_due stays None until a fix is available
        return "final_report", final_report_due
    return None, None


def hours_left(due: datetime | None, now: datetime) -> float | None:
    if due is None:
        return None
    seconds = (as_utc(due) - now).total_seconds()
    return round(seconds / 3600, 1)
