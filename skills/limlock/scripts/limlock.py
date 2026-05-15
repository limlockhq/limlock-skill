"""Limlock API helper for the Claude Code skill.

Stdlib-only Python 3 client for the five Limlock coordination primitives.
Each function maps directly to one POST endpoint on https://api.limlock.com
(or whatever LIMLOCK_API_BASE_URL points at).

Snake_case at the Python interface; camelCase on the wire. Province "ON"
and country "CA" are hardcoded inside create_intent — callers don't pass
them. Errors come back as LimlockError with status, code, message,
details lifted from the JSON-RPC-shaped error body.

CLI passthrough at the bottom lets the skill invoke this from bash:
    python limlock.py create_intent '{"creator_name":"Dylan","group_size":1,"lat":43.65,"lng":-79.38}'

Result JSON is printed to stdout; LimlockError fields print to stderr and
the process exits non-zero. Pipeable.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from typing import Any


class LimlockError(Exception):
    """API-level failure. status = HTTP code, code = JSON-RPC code (-32602
    for invalid params / state errors, -32603 for internal). message is the
    server's error string; details is the optional structured payload."""

    def __init__(
        self,
        status: int | None,
        code: int | None,
        message: str,
        details: Any | None = None,
    ) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.details = details

    def __repr__(self) -> str:
        return f"LimlockError(status={self.status}, code={self.code}, message={self.message!r})"


# ── public API ────────────────────────────────────────────────────────


def create_intent(
    creator_name: str,
    group_size: int,
    lat: float,
    lng: float,
    *,
    radius_km: int = 50,
    expires_in_hours: float = 24,
    message: str | None = None,
) -> dict[str, Any]:
    """Open a coordination intent for 1–4 golfers near (lat, lng) in Ontario.

    Returns {"id", "joinUrl", "creatorToken"}. Share the joinUrl with the
    other participants. Province "ON" / country "CA" are hardcoded.
    """
    body: dict[str, Any] = {
        "creatorName": creator_name,
        "groupSize": group_size,
        "lat": lat,
        "lng": lng,
        "radiusKm": radius_km,
        "expiresInHours": expires_in_hours,
        "province": "ON",
        "country": "CA",
    }
    if message is not None:
        body["message"] = message
    return _post("/actions/create-intent", body)


def submit_constraints(
    intent_id: str,
    player_name: str,
    dates: list[dict[str, str]],
    *,
    max_price_cents: int | None = None,
    holes_preference: int | None = None,
    cart_required: bool = False,
    device_token: str | None = None,
) -> dict[str, Any]:
    """Record one named participant's availability and preferences.

    dates is a list of {date: "YYYY-MM-DD", earliest_time | earliestTime,
    latest_time | latestTime} dicts (HH:MM 24h). Returns {"ok",
    "deviceToken"}. The deviceToken is the participant's opaque coordination
    token — pass it back on cast_vote.
    """
    body: dict[str, Any] = {
        "intentId": intent_id,
        "playerName": player_name,
        "dates": [_normalize_date(d) for d in dates],
        "cartRequired": cart_required,
    }
    if max_price_cents is not None:
        body["maxPriceCents"] = max_price_cents
    if holes_preference is not None:
        body["holesPreference"] = holes_preference
    if device_token is not None:
        body["deviceToken"] = device_token
    return _post("/actions/submit-constraints", body)


def resolve_options(intent_id: str) -> dict[str, Any]:
    """Intersect submitted constraints into ranked tee-time options.

    Returns {"options": [...]}. Fails with LimlockError(status=400,
    code=-32602, message="Still collecting (N/M players submitted)") when
    fewer than groupSize participants have submitted.
    """
    return _post("/actions/resolve-options", {"intentId": intent_id})


def cast_vote(
    intent_id: str,
    player_name: str,
    option_id: str,
    *,
    device_token: str | None = None,
) -> dict[str, Any]:
    """Record one participant's vote on one returned option."""
    body: dict[str, Any] = {
        "intentId": intent_id,
        "playerName": player_name,
        "optionId": option_id,
    }
    if device_token is not None:
        body["deviceToken"] = device_token
    return _post("/actions/cast-vote", body)


def booking_handoff(intent_id: str) -> dict[str, Any]:
    """Return current intent state + external booking URLs.

    Limlock never books. Open the winning option's bookingUrl in a browser
    to complete the reservation on the course's own site.
    """
    return _post("/actions/booking-handoff", {"intentId": intent_id})


# ── internals ─────────────────────────────────────────────────────────


# Cloudflare's default WAF 403s the bare Python-urllib User-Agent —
# identifying ourselves unblocks the call and is the right thing for
# request logs.
_USER_AGENT = "limlock-skill/0.2 (+https://limlock.com)"


def _base_url() -> str:
    return os.environ.get("LIMLOCK_API_BASE_URL", "https://api.limlock.com").rstrip("/")


def _normalize_date(d: dict[str, str]) -> dict[str, str]:
    """Accept either snake_case or camelCase keys; emit the camelCase wire shape."""
    try:
        return {
            "date": d["date"],
            "earliestTime": d.get("earliestTime") or d["earliest_time"],
            "latestTime": d.get("latestTime") or d["latest_time"],
        }
    except KeyError as e:
        raise LimlockError(
            status=None,
            code=None,
            message=f"Bad date entry — missing key: {e.args[0]}",
        ) from None


def _post(path: str, body: dict[str, Any]) -> dict[str, Any]:
    url = _base_url() + path
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "content-type": "application/json",
            "accept": "application/json",
            "user-agent": _USER_AGENT,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        # API errors come back as { error, message, code, details? }
        try:
            err_body = json.loads(e.read().decode("utf-8"))
        except (ValueError, OSError):
            err_body = {}
        raise LimlockError(
            status=e.code,
            code=err_body.get("code"),
            message=err_body.get("error") or err_body.get("message") or e.reason,
            details=err_body.get("details"),
        ) from None
    except urllib.error.URLError as e:
        raise LimlockError(
            status=None,
            code=None,
            message=f"Network error reaching {url}: {e.reason}",
        ) from None


# ── CLI passthrough ───────────────────────────────────────────────────


_METHODS = {
    "create_intent": create_intent,
    "submit_constraints": submit_constraints,
    "resolve_options": resolve_options,
    "cast_vote": cast_vote,
    "booking_handoff": booking_handoff,
}


def _cli(argv: list[str]) -> int:
    if len(argv) < 2:
        print("usage: python limlock.py <method> [json-args]", file=sys.stderr)
        print(f"methods: {', '.join(_METHODS)}", file=sys.stderr)
        return 2
    method_name = argv[1]
    if method_name not in _METHODS:
        print(f"unknown method: {method_name}", file=sys.stderr)
        print(f"methods: {', '.join(_METHODS)}", file=sys.stderr)
        return 2
    args: dict[str, Any] = json.loads(argv[2]) if len(argv) >= 3 else {}
    try:
        result = _METHODS[method_name](**args)
        print(json.dumps(result))
        return 0
    except LimlockError as e:
        err_out: dict[str, Any] = {
            "error": e.message,
            "code": e.code,
            "status": e.status,
        }
        if e.details is not None:
            err_out["details"] = e.details
        print(json.dumps(err_out), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(_cli(sys.argv))
