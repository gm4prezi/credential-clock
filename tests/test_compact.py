"""Tests for eNLC compact coverage math."""

from credential_clock import (
    ENLC_MEMBER_STATES,
    covered_states,
    grants_practice_privilege,
    is_compact_state,
)


def test_is_compact_state_member():
    assert is_compact_state("GA") is True


def test_is_compact_state_non_member():
    # California is not an eNLC member jurisdiction.
    assert is_compact_state("CA") is False


def test_is_compact_state_is_case_insensitive():
    assert is_compact_state("ga") is True
    assert is_compact_state(" Tx ") is True


def test_covered_states_compact_home_returns_full_set():
    covered = covered_states("GA")
    assert covered == {s.upper() for s in ENLC_MEMBER_STATES}
    assert "TX" in covered
    assert "CA" not in covered


def test_covered_states_non_compact_home_returns_only_home():
    assert covered_states("CA") == {"CA"}


def test_covered_states_non_compact_home_is_case_normalized():
    assert covered_states("ca") == {"CA"}


def test_grants_practice_privilege_two_compact_states_true():
    assert grants_practice_privilege("GA", "TX") is True


def test_grants_practice_privilege_compact_home_non_compact_target_false():
    assert grants_practice_privilege("GA", "CA") is False


def test_grants_practice_privilege_non_compact_home_other_target_false():
    assert grants_practice_privilege("CA", "TX") is False


def test_grants_practice_privilege_same_state_always_true():
    # A single-state license still lets you practice in your own state.
    assert grants_practice_privilege("CA", "CA") is True
    assert grants_practice_privilege("ca", "CA") is True


def test_members_override_changes_result():
    custom = {"GA", "FL"}
    assert is_compact_state("GA", members=custom) is True
    assert is_compact_state("TX", members=custom) is False
    assert covered_states("GA", members=custom) == {"GA", "FL"}
    assert grants_practice_privilege("GA", "FL", members=custom) is True
    assert grants_practice_privilege("GA", "TX", members=custom) is False
