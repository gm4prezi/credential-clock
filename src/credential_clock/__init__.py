"""credential-clock: credential expiry, renewal windows, and compact coverage math.

A small, pure-standard-library toolkit for the everyday questions behind
healthcare credential readiness:

* Who is expiring, and when?
* Who is ready to start right now, and who is "expiring soon"?
* Where can a compact-licensed nurse practice?

The library is deterministic by design. Every function that needs the current
date takes a ``today`` argument so results are stable and easy to test.
"""

from .credential import (
    Credential,
    Status,
    days_to_expiry,
    expiring_within,
    in_renewal_window,
    status,
    summarize,
)
from .compact import (
    ENLC_MEMBER_STATES,
    covered_states,
    grants_practice_privilege,
    is_compact_state,
)

__all__ = [
    "Credential",
    "Status",
    "days_to_expiry",
    "status",
    "in_renewal_window",
    "expiring_within",
    "summarize",
    "ENLC_MEMBER_STATES",
    "is_compact_state",
    "covered_states",
    "grants_practice_privilege",
]

__version__ = "0.1.0"
