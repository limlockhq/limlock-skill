# Limlock API reference

All five endpoints are POST against `https://api.limlock.com/actions/*` (overridable via `LIMLOCK_API_BASE_URL`). Content-type `application/json`. No authentication. The Python helper at `scripts/limlock.py` wraps each one.

The wire format is camelCase. The Python helper accepts snake_case kwargs and translates internally — when invoking via the helper, use snake_case in your JSON; when reading API responses, expect camelCase.

## `create_intent`

Opens a coordination intent for 1–4 golfers in Ontario.

**Helper call:**

```bash
python scripts/limlock.py create_intent '{
  "creator_name": "Dylan",
  "group_size": 4,
  "lat": 43.6532,
  "lng": -79.3832,
  "radius_km": 50,
  "expires_in_hours": 24,
  "message": "Saturday morning round near Toronto."
}'
```

**Required fields:** `creator_name`, `group_size`, `lat`, `lng`.
**Optional:** `radius_km` (default 50, max 200), `expires_in_hours` (default 24, max 168), `message` (≤200 chars).
**Hardcoded:** `province: "ON"`, `country: "CA"` — the helper sets these. Don't pass them.

**Response:**

```json
{
  "id": "<intent UUID>",
  "joinUrl": "https://limlock.com/join/<intent UUID>",
  "creatorToken": "<opaque coordination token>"
}
```

Share the `joinUrl` with participants. The `creatorToken` is the host's opaque coordination identifier for future notification flows; persist it client-side if you'll need it.

## `submit_constraints`

Records one named participant's availability and preferences.

**Helper call:**

```bash
python scripts/limlock.py submit_constraints '{
  "intent_id": "<id>",
  "player_name": "Priya",
  "dates": [
    {"date": "2026-06-06", "earliest_time": "08:00", "latest_time": "12:30"},
    {"date": "2026-06-07", "earliest_time": "09:00", "latest_time": "13:00"}
  ],
  "max_price_cents": 12000,
  "holes_preference": 18,
  "cart_required": false
}'
```

**Required:** `intent_id`, `player_name`, `dates` (1–14 entries, each with `date` / `earliest_time` / `latest_time` in `HH:MM` 24-hour).
**Optional:** `max_price_cents` (per-player ceiling), `holes_preference` (9 or 18), `cart_required` (default false), `device_token` (for resubmitting an existing player's constraints).

**Response:**

```json
{ "ok": true, "deviceToken": "<opaque participant token>" }
```

Persist `deviceToken` per player. Resubmitting the same `player_name` without it returns 401 (token mismatch). Passing it back lets the player edit their submitted constraints.

## `resolve_options`

Intersects all submitted constraints into ranked tee-time options.

**Helper call:**

```bash
python scripts/limlock.py resolve_options '{"intent_id": "<id>"}'
```

**Required:** `intent_id`.

**Response:**

```json
{
  "options": [
    {
      "id": "<option UUID>",
      "intentId": "<intent UUID>",
      "teeTimeId": "<tee-time UUID>",
      "courseId": "<course UUID>",
      "courseName": "Glen Abbey Golf Club",
      "date": "2026-06-06",
      "time": "09:00",
      "holes": 18,
      "priceCents": 11500,
      "cartIncluded": false,
      "bookingUrl": "https://chronogolf.com/...",
      "rank": 1,
      "score": 0.94,
      "voteCount": 0,
      "isWinner": false,
      "weather": null,
      "stale": false,
      "verifiedAt": "2026-05-13T15:30:00+00:00"
    }
  ]
}
```

Each option is what the user can book. Quote `courseName`, `date`, `time`, formatted price, and the `bookingUrl` exactly. Don't reorder; `rank: 1` is the matcher's best fit.

**Errors:**
- **400** `"Still collecting (N/M players submitted)"` — fewer constraints than `group_size`. Surface the count to the user, don't retry. See `details/multi-principal.md`.
- **400** `"Intent is winner, cannot re-resolve"` — terminal state. Use `booking_handoff` instead.
- **404** intent not found.

## `cast_vote`

Records one participant's vote on one returned option.

**Helper call:**

```bash
python scripts/limlock.py cast_vote '{
  "intent_id": "<id>",
  "player_name": "Priya",
  "option_id": "<option UUID returned by resolve_options>",
  "device_token": "<from submit_constraints>"
}'
```

**Required:** `intent_id`, `player_name`, `option_id`.
**Optional:** `device_token` (recommended — proves the voter is the same person who submitted constraints under that name).

**Response:** `{ "ok": true }`.

The intent transitions to `winner` when every named participant has voted for the same option, or stays in `voting` until they have. Ties surface as multiple `isWinner: true` options on the next `booking_handoff` — the group is expected to coordinate offline in the rare tie case.

## `booking_handoff`

Returns current intent state, all submitted constraints, all options with their vote tallies, and all votes. The winner's `bookingUrl` is the external link the user follows to complete the reservation on the course's site.

**Helper call:**

```bash
python scripts/limlock.py booking_handoff '{"intent_id": "<id>"}'
```

**Response shape:**

```json
{
  "intent": {
    "id": "...",
    "creatorName": "Dylan",
    "groupSize": 4,
    "status": "winner",
    "message": "...",
    "lat": 43.6532,
    "lng": -79.3832,
    "radiusKm": 50,
    "expiresAt": "2026-06-01T04:00:00Z",
    "createdAt": "...",
    "updatedAt": "..."
  },
  "constraints": [ /* PlayerConstraint[] */ ],
  "options": [ /* IntentOption[] — winner has isWinner: true */ ],
  "votes": [ { "playerName": "...", "optionId": "..." }, ... ]
}
```

When `intent.status === "winner"`, find the option with `isWinner: true` and surface its `bookingUrl`. Limlock has not booked anything — the user opens the URL on the course's own site to complete the reservation.

## Intent status state machine

```
collecting → resolving → voting → winner
                              \→ expired (no consensus by expiresAt)
                              \→ cancelled (creator action)
```

- **collecting** — accepting `submit_constraints`. `resolve_options` returns 400 "Still collecting".
- **resolving** — matcher running. Brief transient state; don't call `resolve_options` again.
- **voting** — options exist, `cast_vote` open. Constraints can still be edited (re-submitting triggers a new resolve).
- **winner** — every participant voted for the same option. `booking_handoff` surfaces the URL.
- **expired** / **cancelled** — terminal. All write endpoints return 400.
