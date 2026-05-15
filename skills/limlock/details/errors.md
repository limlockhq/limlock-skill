# Error handling

The helper raises `LimlockError` for every non-2xx response and for network failures. Three useful fields on the exception:

- `status` — HTTP status code (400 / 401 / 404 / 500). `None` for network errors.
- `code` — JSON-RPC code lifted from the response body. `-32602` for invalid params / state errors, `-32603` for internal server errors. `None` for transport-level failures.
- `message` — server's error string (e.g., `"Still collecting (1/4 players submitted)"`).
- `details` — optional structured payload (validation errors carry zod's flattened error tree here).

CLI-level: the helper exits non-zero and emits the error as JSON on stderr:

```json
{ "error": "Still collecting (1/4 players submitted)", "code": -32602, "status": 400 }
```

## HTTP code map

| Status | When | Recovery |
|---|---|---|
| **400** | `"Still collecting (N/M players submitted)"` — `resolve_options` called before all participants submitted | Surface count, do NOT retry. Wait for more submissions. |
| **400** | `"Intent is winner, cannot re-resolve"` — `resolve_options` on a finalized intent | Use `booking_handoff` instead. |
| **400** | `"Intent is <status>, can't accept constraints"` — submit/vote on a terminal-state intent | Surface "intent expired / cancelled," offer to create a new one. |
| **400** | `"At least one date is required"` — `submit_constraints` with empty `dates` | Ask the user for at least one date window. |
| **400** | Validation error — bad UUID, bad time format, missing required field | Inspect `details` for the field-level error; ask the user for the missing/malformed value. |
| **401** | `"Invalid player token"` — `cast_vote` / `submit_constraints` resubmit with wrong `device_token` | Surface honestly. The user submitting must be the original participant. If the original participant is unavailable, the host should add the person via the join URL as a new participant (if `group_size` allows). |
| **404** | `"Intent not found"` — `intent_id` doesn't exist or expired and was purged | Surface honestly. Offer to create a new intent. |
| **500** | Internal server error | Do NOT retry silently. Surface "Limlock is having trouble — try again in a minute." |

## JSON-RPC code semantics

The API's underlying transport is JSON-RPC. The Action proxy maps codes to HTTP status, but the codes themselves are preserved in the response body and can be checked when you need finer discrimination than HTTP status allows:

| Code | Meaning |
|---|---|
| `-32602` | Invalid params or state error. Most user-facing failures. |
| `-32603` | Internal server error. Always paired with HTTP 500. |
| `-32601` | Method not found. Should not occur in practice — Action routes are fixed. |

## Recovery patterns

### Retry-safe vs not

- **Retry-safe** (idempotent): `resolve_options`, `booking_handoff`, `create_intent` (though each retry creates a new intent). Network blips are fine to retry once.
- **Not retry-safe**: `submit_constraints` (creates a constraint row; resubmit with `device_token` is an explicit edit), `cast_vote` (idempotent on a `(intent, player)` pair but voting twice for different options is a logic error you should surface).

### Surface vs stop

Always surface the message verbatim to the user. Don't translate "Still collecting (1/4)" into "Some players haven't submitted yet" — the count is information the user needs.

Stop on 500. Don't retry. Tell the user Limlock is having trouble.

### Network-level failures

`LimlockError(status=None, code=None, message="Network error reaching <url>: ...")` indicates the helper couldn't reach the API. This is genuinely a retry candidate — a single retry after 5 seconds is reasonable. Two failures in a row → tell the user Limlock is unreachable, suggest checking https://limlock.com manually.

## Anti-patterns

- **Don't retry "Still collecting"** automatically. The state will not change without a new write from a participant.
- **Don't invent participants** to push count past `group_size`. The state machine will then transition prematurely with bogus constraints, producing bad options.
- **Don't paper over 401** by trying the call without `device_token`. The first write under a `player_name` issues a token; the API will reject subsequent writes that don't present it.
- **Don't claim "I've booked your tee time"** on any successful response. Limlock never books. The `bookingUrl` is the user's manual handoff target.
