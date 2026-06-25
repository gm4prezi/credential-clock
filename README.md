# credential-clock

A small, dependency-free Python library for the everyday math behind healthcare
credential readiness: who is expiring, who is ready to start, and where a
compact-licensed nurse can practice.

It answers three recurring questions:

1. **Expiry.** How many days until a credential expires, and is it active,
   expiring soon, or already expired?
2. **Renewal.** Has a credential entered its renewal window yet?
3. **Compact coverage.** Given a home state, which states does an enhanced Nurse
   Licensure Compact (eNLC) license cover, and does it grant practice privilege
   in a specific target state?

Everything is pure standard library (`datetime`, `enum`, `dataclasses`). There
are no runtime dependencies.

## Why this exists

Credential operations live and die on dates. A license that lapses turns a
"clear to start" worker into an "expiring soon" risk overnight, and a compact
license that looks portable may not actually cover the state where someone is
being deployed. This library isolates that date and coverage math into small,
testable, deterministic functions so the rest of an application does not have to
re-derive it.

The functions never call `date.today()` internally. You pass the current date in
as a `today` argument. That keeps results deterministic and makes tests stable.

## Install

```bash
pip install credential-clock
```

For local development from a clone:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

## Core concepts

A `Credential` is an immutable record of one credential held by one person in
one US jurisdiction.

```python
from datetime import date
from credential_clock import Credential

rn = Credential(
    credential_type="RN",
    jurisdiction="GA",
    holder_id="nurse-123",
    issue_date=date(2024, 1, 1),
    expiry_date=date(2026, 9, 1),
)
```

A credential is valid through the end of `expiry_date` and expired the day
after.

### Status: active, expiring soon, expired

```python
from credential_clock import status, days_to_expiry, Status

today = date(2026, 6, 25)

days_to_expiry(rn, today)            # 68
status(rn, today, warn_days=60)      # Status.ACTIVE
status(rn, date(2026, 8, 1), 60)     # Status.EXPIRING_SOON
status(rn, date(2026, 9, 2), 60)     # Status.EXPIRED
```

`warn_days` is the size of the warning window. The boundary is inclusive:
exactly `warn_days` of remaining life counts as `EXPIRING_SOON`.

### Renewal window

```python
from credential_clock import in_renewal_window

in_renewal_window(rn, date(2026, 6, 25), window_days=90)   # True if within 90 days of expiry
```

The window opens `window_days` before expiry and stays open through the expiry
date. An already-expired credential is past its window, not in it.

### Roster-level helpers

```python
from credential_clock import expiring_within, summarize

roster = [rn, ...]

# Credentials expiring within 30 days, most urgent first.
soon = expiring_within(roster, days=30, today=today)

# Counts by status. Every status key is always present.
summarize(roster, today, warn_days=60)
# {Status.ACTIVE: 12, Status.EXPIRING_SOON: 3, Status.EXPIRED: 1}
```

`expiring_within` is sorted by expiry date ascending, with a stable tiebreak on
`holder_id` then `credential_type`, and it includes credentials that have
already expired.

## Compact coverage (eNLC)

The enhanced Nurse Licensure Compact lets a nurse hold one multistate license in
their primary state of residence and practice in other compact member states
without obtaining additional licenses.

```python
from credential_clock import (
    is_compact_state,
    covered_states,
    grants_practice_privilege,
)

is_compact_state("GA")                      # True
is_compact_state("CA")                      # False (California is not a member)

covered_states("GA")                        # set of all compact member states
covered_states("CA")                        # {"CA"} only, single-state license

grants_practice_privilege("GA", "TX")       # True, both are compact members
grants_practice_privilege("GA", "CA")       # False, target is not a member
grants_practice_privilege("CA", "CA")       # True, you can always work where licensed
```

State codes are case-insensitive and whitespace-trimmed.

### Important caveat: confirm against NCSBN

Compact membership changes over time as states enact and implement the compact.
The member set in this library reflects publicly published NCSBN membership and
is provided as a sensible default, not as legal or licensing authority. Always
confirm the current membership against the National Council of State Boards of
Nursing (NCSBN) before relying on it operationally.

The member set is exposed as the constant `ENLC_MEMBER_STATES` and every compact
function accepts a `members` override so you can supply your own confirmed list:

```python
from credential_clock import covered_states, ENLC_MEMBER_STATES

my_confirmed_members = set(ENLC_MEMBER_STATES) | {"XX"}   # your reviewed set
covered_states("GA", members=my_confirmed_members)
```

## API summary

| Function | Returns | Purpose |
| --- | --- | --- |
| `days_to_expiry(cred, today)` | `int` | Days until expiry. Negative if already expired. |
| `status(cred, today, warn_days=60)` | `Status` | ACTIVE, EXPIRING_SOON, or EXPIRED. |
| `in_renewal_window(cred, today, window_days=90)` | `bool` | Whether the renewal window is open. |
| `expiring_within(creds, days, today)` | `list[Credential]` | Sorted list expiring within a horizon. |
| `summarize(creds, today, warn_days=60)` | `dict[Status, int]` | Counts by status. |
| `is_compact_state(state, members=None)` | `bool` | Whether a state is an eNLC member. |
| `covered_states(home_state, members=None)` | `set[str]` | States a home license covers. |
| `grants_practice_privilege(home, target, members=None)` | `bool` | Whether a home license works in a target state. |

## License

MIT. See [LICENSE](LICENSE).
