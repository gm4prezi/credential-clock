"""Enhanced Nurse Licensure Compact (eNLC) coverage math.

The eNLC lets a nurse hold one multistate license in their primary state of
residence and practice in other compact member states without obtaining
additional licenses. This module models the "where can this person practice"
question using the publicly known set of compact member states.

IMPORTANT: Compact membership changes over time as states enact or implement
the compact. The set below reflects publicly published NCSBN membership and
should be confirmed against the current NCSBN list
(https://www.ncsba.org / https://www.nursecompact.com) before any operational
use. The member set is exposed as :data:`ENLC_MEMBER_STATES` and can be
overridden by passing your own ``members`` set to the functions here.
"""

from __future__ import annotations

from typing import FrozenSet, Optional, Set

# Publicly known eNLC member jurisdictions (USPS codes).
#
# This list represents states and territories that have implemented the
# enhanced Nurse Licensure Compact. Membership evolves, so treat this as a
# sensible default and confirm against NCSBN before relying on it.
ENLC_MEMBER_STATES: FrozenSet[str] = frozenset(
    {
        "AL",  # Alabama
        "AR",  # Arkansas
        "AZ",  # Arizona
        "CO",  # Colorado
        "DE",  # Delaware
        "FL",  # Florida
        "GA",  # Georgia
        "IA",  # Iowa
        "ID",  # Idaho
        "IN",  # Indiana
        "KS",  # Kansas
        "KY",  # Kentucky
        "LA",  # Louisiana
        "MD",  # Maryland
        "ME",  # Maine
        "MO",  # Missouri
        "MS",  # Mississippi
        "MT",  # Montana
        "NC",  # North Carolina
        "ND",  # North Dakota
        "NE",  # Nebraska
        "NH",  # New Hampshire
        "NJ",  # New Jersey
        "NM",  # New Mexico
        "OH",  # Ohio
        "OK",  # Oklahoma
        "PA",  # Pennsylvania
        "SC",  # South Carolina
        "SD",  # South Dakota
        "TN",  # Tennessee
        "TX",  # Texas
        "UT",  # Utah
        "VA",  # Virginia
        "VT",  # Vermont
        "WA",  # Washington
        "WI",  # Wisconsin
        "WV",  # West Virginia
        "WY",  # Wyoming
        "GU",  # Guam
    }
)


def _normalize(state: str) -> str:
    """Normalize a state code to uppercase, trimmed form."""

    if not isinstance(state, str):
        raise TypeError("state must be a string USPS code")
    return state.strip().upper()


def is_compact_state(state: str, members: Optional[Set[str]] = None) -> bool:
    """Return True if ``state`` is an eNLC member jurisdiction.

    Args:
        state: A two-letter USPS state or territory code (case-insensitive).
        members: Optional override for the member set. Defaults to
            :data:`ENLC_MEMBER_STATES`.
    """

    pool = ENLC_MEMBER_STATES if members is None else members
    return _normalize(state) in {_normalize(s) for s in pool}


def covered_states(home_state: str, members: Optional[Set[str]] = None) -> Set[str]:
    """Return the set of states where a license issued in ``home_state`` works.

    If ``home_state`` is a compact member, the multistate license covers every
    compact member jurisdiction, so the full member set is returned. If
    ``home_state`` is not a member, the license is single-state and only the
    home state itself is returned.

    The returned set always uses normalized (uppercase) codes.
    """

    pool = ENLC_MEMBER_STATES if members is None else members
    home = _normalize(home_state)
    normalized_pool = {_normalize(s) for s in pool}

    if home in normalized_pool:
        return set(normalized_pool)
    return {home}


def grants_practice_privilege(
    home_state: str,
    target_state: str,
    members: Optional[Set[str]] = None,
) -> bool:
    """Return True if a ``home_state`` license grants practice in ``target_state``.

    A practice privilege exists when both states are compact members (the
    multistate-license case), or when the target state is simply the home state
    itself (you can always practice where you are licensed).
    """

    home = _normalize(home_state)
    target = _normalize(target_state)
    if home == target:
        return True
    return target in covered_states(home, members=members) and is_compact_state(
        home, members=members
    )
