"""Credential expiry and renewal-window math.

The core type is :class:`Credential`, an immutable record of a single
credential held by a single person in a single US jurisdiction. Every function
that depends on "now" takes an explicit ``today`` argument so the logic is
deterministic and trivial to test.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import Enum


class Status(str, Enum):
    """Readiness status of a credential relative to a given date."""

    ACTIVE = "ACTIVE"
    EXPIRING_SOON = "EXPIRING_SOON"
    EXPIRED = "EXPIRED"


@dataclass(frozen=True)
class Credential:
    """An immutable credential record.

    Attributes:
        credential_type: Free-form label, for example ``"RN"`` or ``"DEA"``.
        jurisdiction: Two-letter US state or territory code, for example ``"GA"``.
        holder_id: Stable identifier for the credential holder.
        issue_date: The date the credential was issued.
        expiry_date: The date the credential expires. A credential is treated as
            valid through the end of ``expiry_date`` and expired the day after.
    """

    credential_type: str
    jurisdiction: str
    holder_id: str
    issue_date: date
    expiry_date: date

    def __post_init__(self) -> None:
        if self.expiry_date < self.issue_date:
            raise ValueError("expiry_date cannot be earlier than issue_date")


def days_to_expiry(cred: Credential, today: date) -> int:
    """Return the number of days from ``today`` until the credential expires.

    A positive number means days remaining. Zero means the credential expires
    today. A negative number means the credential expired that many days ago.
    """

    return (cred.expiry_date - today).days


def status(cred: Credential, today: date, warn_days: int = 60) -> Status:
    """Classify a credential as ACTIVE, EXPIRING_SOON, or EXPIRED.

    Args:
        cred: The credential to classify.
        today: The reference date.
        warn_days: The size of the warning window, in days. A credential whose
            remaining life is at or below ``warn_days`` (but not yet expired) is
            EXPIRING_SOON. The boundary is inclusive: exactly ``warn_days`` days
            of remaining life counts as EXPIRING_SOON.
    """

    if warn_days < 0:
        raise ValueError("warn_days must not be negative")

    remaining = days_to_expiry(cred, today)
    if remaining < 0:
        return Status.EXPIRED
    if remaining <= warn_days:
        return Status.EXPIRING_SOON
    return Status.ACTIVE


def in_renewal_window(cred: Credential, today: date, window_days: int = 90) -> bool:
    """Return True if the credential has entered its renewal window.

    The renewal window opens ``window_days`` before expiry and stays open
    through the expiry date itself. An already-expired credential is not "in the
    renewal window"; it is past it.
    """

    if window_days < 0:
        raise ValueError("window_days must not be negative")

    remaining = days_to_expiry(cred, today)
    return 0 <= remaining <= window_days


def expiring_within(creds, days: int, today: date):
    """Return credentials expiring within ``days`` of ``today``.

    Includes credentials that are already expired (they are, trivially, within
    any forward-looking window). The result is sorted by expiry date ascending,
    so the most urgent credentials come first. Ties are broken by holder_id then
    credential_type for a stable, deterministic order.
    """

    if days < 0:
        raise ValueError("days must not be negative")

    selected = [c for c in creds if days_to_expiry(c, today) <= days]
    return sorted(
        selected,
        key=lambda c: (c.expiry_date, c.holder_id, c.credential_type),
    )


def summarize(creds, today: date, warn_days: int = 60):
    """Return a count of credentials in each status.

    The returned dict always contains every :class:`Status` key, even when the
    count is zero, so callers can render a complete summary without guarding for
    missing keys.
    """

    counts = {s: 0 for s in Status}
    for cred in creds:
        counts[status(cred, today, warn_days=warn_days)] += 1
    return counts
