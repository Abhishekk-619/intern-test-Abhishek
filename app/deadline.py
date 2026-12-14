"""
Access-deadline checker ("make it yours" feature).

Uses only the rules in §5: 12 weeks of access from the enrolment date, one
4-week extension that must be requested BEFORE access ends, and no
extensions after access has ended.

Why this feature: a missed extension window is the one mistake in the guide
that cannot be undone (§5). The Q&A can tell a learner the rule, but only a
date calculation can tell them "you have 9 days left, ask now".
"""
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Optional

ACCESS_WEEKS = 12
EXTENSION_WEEKS = 4
NUDGE_DAYS = 14  # start warning two weeks before access ends


@dataclass
class AccessStatus:
    access_ends: date
    days_left: int
    can_request_extension: bool
    message: str


def access_status(
    enrolment_date: date,
    today: Optional[date] = None,
    extension_used: bool = False,
) -> AccessStatus:
    today = today or date.today()
    if enrolment_date > today:
        raise ValueError("enrolment date is in the future")

    weeks = ACCESS_WEEKS + (EXTENSION_WEEKS if extension_used else 0)
    # Access runs for `weeks` weeks from the enrolment date; we treat the
    # last day of access as the day before the anniversary (assumption).
    access_ends = enrolment_date + timedelta(weeks=weeks) - timedelta(days=1)
    days_left = (access_ends - today).days
    ends = access_ends.strftime("%d %b %Y")

    if days_left < 0:
        msg = (
            f"Your access ended on {ends}. Extensions cannot be granted after "
            "access has ended (§5). Please contact learner support through the "
            "Help button."
        )
        return AccessStatus(access_ends, days_left, False, msg)

    if extension_used:
        msg = (
            f"Your access, including your extension, ends on {ends} "
            f"({days_left} day(s) left). Only one extension is allowed (§5)."
        )
        return AccessStatus(access_ends, days_left, False, msg)

    if days_left <= NUDGE_DAYS:
        msg = (
            f"Heads up: your access ends on {ends}, in {days_left} day(s). "
            "If you need more time, request your one 4-week extension through "
            "the Help button now. It cannot be granted after access ends (§5)."
        )
    else:
        msg = (
            f"Your access ends on {ends} ({days_left} days left). You can "
            "request one 4-week extension through the Help button any time "
            "before then (§5)."
        )
    return AccessStatus(access_ends, days_left, True, msg)
