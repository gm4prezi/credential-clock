"""Tests for expiry, status, renewal window, and roster math."""

from datetime import date

import pytest

from credential_clock import (
    Credential,
    Status,
    days_to_expiry,
    expiring_within,
    in_renewal_window,
    status,
    summarize,
)

TODAY = date(2026, 6, 25)


def make(expiry, holder_id="nurse-1", credential_type="RN", jurisdiction="GA"):
    """Build a credential expiring on ``expiry`` with an earlier issue date."""

    return Credential(
        credential_type=credential_type,
        jurisdiction=jurisdiction,
        holder_id=holder_id,
        issue_date=date(2024, 1, 1),
        expiry_date=expiry,
    )


def test_days_to_expiry_future():
    cred = make(date(2026, 7, 25))
    assert days_to_expiry(cred, TODAY) == 30


def test_days_to_expiry_today_is_zero():
    cred = make(TODAY)
    assert days_to_expiry(cred, TODAY) == 0


def test_days_to_expiry_past_is_negative():
    cred = make(date(2026, 6, 20))
    assert days_to_expiry(cred, TODAY) == -5


def test_status_active_well_before_warning():
    cred = make(date(2026, 12, 31))
    assert status(cred, TODAY, warn_days=60) == Status.ACTIVE


def test_status_expiring_soon_boundary_exactly_at_warn_days():
    # Exactly warn_days of life remaining is inclusive -> EXPIRING_SOON.
    cred = make(date(2026, 8, 24))
    assert days_to_expiry(cred, TODAY) == 60
    assert status(cred, TODAY, warn_days=60) == Status.EXPIRING_SOON


def test_status_active_one_day_outside_warn_window():
    cred = make(date(2026, 8, 25))
    assert days_to_expiry(cred, TODAY) == 61
    assert status(cred, TODAY, warn_days=60) == Status.ACTIVE


def test_status_expiring_soon_on_last_valid_day():
    cred = make(TODAY)
    assert status(cred, TODAY, warn_days=60) == Status.EXPIRING_SOON


def test_status_expired_day_after_expiry():
    cred = make(date(2026, 6, 24))
    assert status(cred, TODAY, warn_days=60) == Status.EXPIRED


def test_status_rejects_negative_warn_days():
    cred = make(date(2026, 12, 31))
    with pytest.raises(ValueError):
        status(cred, TODAY, warn_days=-1)


def test_in_renewal_window_just_inside():
    cred = make(date(2026, 9, 23))  # 90 days out
    assert days_to_expiry(cred, TODAY) == 90
    assert in_renewal_window(cred, TODAY, window_days=90) is True


def test_in_renewal_window_just_outside():
    cred = make(date(2026, 9, 24))  # 91 days out
    assert days_to_expiry(cred, TODAY) == 91
    assert in_renewal_window(cred, TODAY, window_days=90) is False


def test_in_renewal_window_on_expiry_date():
    cred = make(TODAY)
    assert in_renewal_window(cred, TODAY, window_days=90) is True


def test_in_renewal_window_expired_is_false():
    cred = make(date(2026, 6, 24))
    assert in_renewal_window(cred, TODAY, window_days=90) is False


def test_credential_rejects_expiry_before_issue():
    with pytest.raises(ValueError):
        Credential(
            credential_type="RN",
            jurisdiction="GA",
            holder_id="x",
            issue_date=date(2026, 1, 1),
            expiry_date=date(2025, 1, 1),
        )


def test_credential_is_frozen():
    cred = make(date(2026, 12, 31))
    with pytest.raises(Exception):
        cred.expiry_date = date(2027, 1, 1)  # type: ignore[misc]


def test_expiring_within_ordering():
    a = make(date(2026, 9, 1), holder_id="a")
    b = make(date(2026, 7, 1), holder_id="b")
    c = make(date(2026, 8, 1), holder_id="c")
    far = make(date(2027, 1, 1), holder_id="d")

    result = expiring_within([a, b, c, far], days=120, today=TODAY)
    assert [cred.holder_id for cred in result] == ["b", "c", "a"]
    assert far not in result


def test_expiring_within_includes_already_expired():
    expired = make(date(2026, 6, 1), holder_id="past")
    soon = make(date(2026, 7, 1), holder_id="soon")
    result = expiring_within([soon, expired], days=30, today=TODAY)
    # Expired sorts first (earliest expiry date).
    assert [c.holder_id for c in result] == ["past", "soon"]


def test_expiring_within_stable_tiebreak_on_same_date():
    same_date = date(2026, 7, 1)
    one = make(same_date, holder_id="z", credential_type="RN")
    two = make(same_date, holder_id="a", credential_type="DEA")
    result = expiring_within([one, two], days=60, today=TODAY)
    assert [c.holder_id for c in result] == ["a", "z"]


def test_expiring_within_rejects_negative_days():
    with pytest.raises(ValueError):
        expiring_within([], days=-1, today=TODAY)


def test_summarize_counts_each_status():
    creds = [
        make(date(2026, 12, 31), holder_id="active"),
        make(date(2026, 8, 24), holder_id="soon"),  # 60 days -> EXPIRING_SOON
        make(date(2026, 6, 24), holder_id="expired"),
    ]
    counts = summarize(creds, TODAY, warn_days=60)
    assert counts == {
        Status.ACTIVE: 1,
        Status.EXPIRING_SOON: 1,
        Status.EXPIRED: 1,
    }


def test_summarize_empty_roster_has_all_keys():
    counts = summarize([], TODAY)
    assert counts == {
        Status.ACTIVE: 0,
        Status.EXPIRING_SOON: 0,
        Status.EXPIRED: 0,
    }
