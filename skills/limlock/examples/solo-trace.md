# Example: solo round near Toronto

A complete trace of the skill handling a solo round. Stub responses match the API shapes from `details/api.md`.

---

**User:** I want to play a round this Saturday morning near Toronto.

**Skill:** Solo or with friends?

**User:** Just me.

**Skill:** *(invokes `create_intent`)*

```bash
python scripts/limlock.py create_intent '{
  "creator_name": "Dylan",
  "group_size": 1,
  "lat": 43.6532,
  "lng": -79.3832,
  "radius_km": 50
}'
```

```json
{
  "id": "7b7e9a49-ef5f-48f4-8f2c-6bb8013e9a33",
  "joinUrl": "https://limlock.com/join/7b7e9a49-ef5f-48f4-8f2c-6bb8013e9a33",
  "creatorToken": "z-AR0eSuZajy_2Stz0YlGS-8fXcFak03"
}
```

**Skill:** Intent open. What's your earliest and latest acceptable tee time on Saturday?

**User:** 8 to noon.

**Skill:** *(invokes `submit_constraints`)*

```bash
python scripts/limlock.py submit_constraints '{
  "intent_id": "7b7e9a49-ef5f-48f4-8f2c-6bb8013e9a33",
  "player_name": "Dylan",
  "dates": [{"date": "2026-06-06", "earliest_time": "08:00", "latest_time": "12:00"}]
}'
```

```json
{ "ok": true, "deviceToken": "u0Q3hN7k_test_token" }
```

**Skill:** *(invokes `resolve_options` — auto-fires when count reaches group_size, but the skill calls it explicitly to be deterministic)*

```bash
python scripts/limlock.py resolve_options '{"intent_id": "7b7e9a49-ef5f-48f4-8f2c-6bb8013e9a33"}'
```

```json
{
  "options": [
    {
      "id": "41b8a4df-0f3f-4cf6-bd5e-e8632ed86d0d",
      "intentId": "7b7e9a49-ef5f-48f4-8f2c-6bb8013e9a33",
      "teeTimeId": "6d090c98-f0bc-41bd-9f2b-ec368bd785f7",
      "courseId": "df2fe5b7-f8aa-4597-b2b9-0c1d630a8751",
      "courseName": "Glen Abbey Golf Club",
      "date": "2026-06-06",
      "time": "09:00",
      "holes": 18,
      "priceCents": 11500,
      "cartIncluded": false,
      "bookingUrl": "https://chronogolf.com/club/glen-abbey?date=2026-06-06&step=options&teetime=6d090c98",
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

**Skill:** One option. Glen Abbey Golf Club, June 6 at 9:00, 18 holes, $115 walking. Vote yes?

**User:** Yes.

**Skill:** *(invokes `cast_vote`)*

```bash
python scripts/limlock.py cast_vote '{
  "intent_id": "7b7e9a49-ef5f-48f4-8f2c-6bb8013e9a33",
  "player_name": "Dylan",
  "option_id": "41b8a4df-0f3f-4cf6-bd5e-e8632ed86d0d",
  "device_token": "u0Q3hN7k_test_token"
}'
```

```json
{ "ok": true }
```

**Skill:** *(invokes `booking_handoff`)*

```bash
python scripts/limlock.py booking_handoff '{"intent_id": "7b7e9a49-ef5f-48f4-8f2c-6bb8013e9a33"}'
```

```json
{
  "intent": {
    "id": "7b7e9a49-ef5f-48f4-8f2c-6bb8013e9a33",
    "creatorName": "Dylan",
    "groupSize": 1,
    "status": "winner",
    "message": null,
    "lat": 43.6532,
    "lng": -79.3832,
    "radiusKm": 50,
    "expiresAt": "2026-06-01T04:00:00Z",
    "createdAt": "2026-05-15T12:00:00Z",
    "updatedAt": "2026-05-15T12:01:00Z"
  },
  "constraints": [ /* Dylan's submission */ ],
  "options": [ /* same option, now isWinner: true */ ],
  "votes": [ { "playerName": "Dylan", "optionId": "41b8a4df-0f3f-4cf6-bd5e-e8632ed86d0d" } ]
}
```

**Skill:** Locked. Open this to book on the course's site — Limlock has not booked anything yet:

`https://chronogolf.com/club/glen-abbey?date=2026-06-06&step=options&teetime=6d090c98`

---

Notes on the trace:
- The skill asks for clarification (solo or group?) before calling the API. Don't call `create_intent` until you have `group_size`, location, and rough date context.
- The skill summarizes the option in plain language but quotes the booking URL verbatim. Don't shorten it.
- The final line is explicit that booking hasn't happened. Limlock is the matcher; the course's site is the bookkeeper.
