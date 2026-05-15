---
name: limlock
description: Coordinate a group golf round in Ontario by calling the Limlock API. Use when 2-4 golfers need to align on a date, course, and tee time, or when a single golfer wants to plan an Ontario tee time. Wraps Limlock's coordination protocol — creates an intent, collects each player's availability constraints, resolves ranked tee-time options, runs a vote, and hands off the course's external booking URL. v0.1 course inventory is concentrated in Ontario, Canada; outside Ontario the API returns empty results.
allowed-tools: Bash(python scripts/limlock.py:*), Read
---

# Limlock — group golf coordination

Coordinate group golf rounds in Ontario by calling Limlock's coordination API. v0.1: Ontario only. Multi-principal: 2-4 named participants align on a date, course, and tee time. Solo (`group_size=1`) is also in scope, same flow minus the share-join-URL step.

## Quick-start

Use the helper at `scripts/limlock.py` for every API call. **Do not invoke the endpoints directly with curl** — the helper handles camelCase translation, the Cloudflare-required User-Agent header, the ISO province/country guardrails, and error parsing into a structured exit code.

```bash
python scripts/limlock.py <method> '<json-args>'
```

Methods: `create_intent`, `submit_constraints`, `resolve_options`, `cast_vote`, `booking_handoff`. Result JSON on stdout; errors as JSON on stderr with non-zero exit.

## Conversation flow

1. Host describes the round → call `create_intent` → return the `joinUrl` for the host to share.
2. Each participant submits — usually the host in chat (you record via `submit_constraints`), others via the join URL (web).
3. When all known participants have submitted, call `resolve_options`. **If you call too early, you'll get HTTP 400 with `"Still collecting (N/M players submitted)"` — surface it, don't retry.**
4. Quote the returned options exactly. Don't reorder, summarize away the `bookingUrl`, or invent details.
5. `cast_vote` per participant per option they approve.
6. `booking_handoff` returns the winner state. Tell the user explicitly that Limlock has not booked — they open the `bookingUrl` on the course's own site to complete the reservation.

## Example: solo round near Toronto

```bash
# Create the intent (group_size=1 means solo)
python scripts/limlock.py create_intent '{
  "creator_name": "Dylan",
  "group_size": 1,
  "lat": 43.6532,
  "lng": -79.3832,
  "radius_km": 50
}'
# → {"id": "...", "joinUrl": "...", "creatorToken": "..."}

# Submit constraints
python scripts/limlock.py submit_constraints '{
  "intent_id": "<id from above>",
  "player_name": "Dylan",
  "dates": [{"date": "2026-06-06", "earliest_time": "08:00", "latest_time": "13:00"}]
}'
# → {"ok": true, "deviceToken": "..."}

# Resolve options
python scripts/limlock.py resolve_options '{"intent_id": "<id>"}'
# → {"options": [...]}
```

See `examples/solo-trace.md` for a full transcript and `examples/group-trace.md` for a foursome including the "Still collecting" 400.

## Deep references

- **`details/api.md`** — endpoint reference: paths, body shapes, response shapes, exact field names, the snake_case ↔ camelCase mapping at the helper boundary.
- **`details/multi-principal.md`** — discipline for handling 2-4 participants. One constraint per named participant. "Bob is flexible" from the host is not authorization to submit for Bob. Roster maintenance. Recovering from the "Still collecting" 400.
- **`details/errors.md`** — HTTP code map, JSON-RPC code semantics, recovery patterns (retry vs surface vs stop).
- **`details/voice.md`** — voice rules. Direct, minimal, a little dry. No emojis, no marketing padding, formatted numbers and times.

## Hard rules

- **Ontario-only.** Decline politely for golf outside Ontario; do not call the API.
- **Do not invent** tee times, courses, prices, vote totals, winners, or booking URLs. Only describe what `resolve_options` or `booking_handoff` returns.
- **Do not claim a tee time is booked.** Booking happens on the course's external site (Chronogolf, Tee-On portal, foreUP, TeeItUp).
- **Do not claim Limlock processes payment.** Payment is external.
- Intent IDs, `creatorToken`, and `deviceToken` are anonymous opaque identifiers, not user accounts.

## Configuration

- `LIMLOCK_API_BASE_URL` — default `https://api.limlock.com`. Override for self-hosted or preview targets.
