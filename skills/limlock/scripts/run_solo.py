#!/usr/bin/env python3
"""End-to-end smoke test of the solo Limlock flow.

Runs against whatever LIMLOCK_API_BASE_URL points at (default
https://api.limlock.com). Useful as both example code and an executable
sanity check after editing limlock.py.

Steps:
  1. create_intent (group_size=1, near Toronto)
  2. submit_constraints (1 player, 1 date window)
  3. resolve_options
  4. cast_vote on first option (if any returned)
  5. booking_handoff

Prints each step's JSON output. Exits non-zero on failure.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

# Make sibling limlock.py importable without installing.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import limlock  # noqa: E402


def _show(step: int, label: str, payload: object) -> None:
    print(f"\n[{step}/5] {label}")
    print(json.dumps(payload, indent=2))


def main() -> int:
    try:
        intent = limlock.create_intent(
            creator_name="SoloDemo",
            group_size=1,
            lat=43.6532,
            lng=-79.3832,
            radius_km=50,
            expires_in_hours=1,
            message="run_solo.py smoke test — disregard.",
        )
        _show(1, "create_intent", intent)

        constraints = limlock.submit_constraints(
            intent_id=intent["id"],
            player_name="Solo",
            dates=[
                {"date": "2026-06-06", "earliest_time": "08:00", "latest_time": "13:00"},
            ],
            cart_required=False,
        )
        _show(2, "submit_constraints", constraints)

        resolved = limlock.resolve_options(intent_id=intent["id"])
        _show(3, "resolve_options", resolved)

        options = resolved.get("options") or []
        if not options:
            print("\n  (no options returned — cannot vote. Stopping after resolve.)")
            return 0

        vote = limlock.cast_vote(
            intent_id=intent["id"],
            player_name="Solo",
            option_id=options[0]["id"],
            device_token=constraints.get("deviceToken"),
        )
        _show(4, "cast_vote", vote)

        handoff = limlock.booking_handoff(intent_id=intent["id"])
        _show(5, "booking_handoff", handoff)
        return 0
    except limlock.LimlockError as e:
        print(
            f"\nLimlockError: status={e.status} code={e.code} message={e.message}",
            file=sys.stderr,
        )
        if e.details is not None:
            print(f"details: {json.dumps(e.details)}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
