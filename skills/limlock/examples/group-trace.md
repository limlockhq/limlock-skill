# Example: foursome with partial submission

A complete trace of the skill handling a 4-person round, including the "Still collecting" 400 when `resolve_options` is called before everyone has submitted. Stub responses match the API shapes from `details/api.md`.

---

**Host (Dylan):** Set up a round for me, Priya, Bob, and Dave near Toronto next Saturday.

**Skill:** *(invokes `create_intent`)*

```bash
python scripts/limlock.py create_intent '{
  "creator_name": "Dylan",
  "group_size": 4,
  "lat": 43.6532,
  "lng": -79.3832,
  "radius_km": 50,
  "message": "Saturday morning round."
}'
```

```json
{
  "id": "7b7e9a49-ef5f-48f4-8f2c-6bb8013e9a33",
  "joinUrl": "https://limlock.com/join/7b7e9a49-ef5f-48f4-8f2c-6bb8013e9a33",
  "creatorToken": "z-AR0eSuZajy_2Stz0YlGS-8fXcFak03"
}
```

**Skill:** Intent open. Share this with Priya, Bob, and Dave so they can submit their availability:

`https://limlock.com/join/7b7e9a49-ef5f-48f4-8f2c-6bb8013e9a33`

What are your own windows on Saturday?

**Host:** 8 to noon.

**Skill:** *(invokes `submit_constraints` for Dylan only — does NOT submit for Priya, Bob, or Dave)*

```bash
python scripts/limlock.py submit_constraints '{
  "intent_id": "7b7e9a49-ef5f-48f4-8f2c-6bb8013e9a33",
  "player_name": "Dylan",
  "dates": [{"date": "2026-06-06", "earliest_time": "08:00", "latest_time": "12:00"}]
}'
```

```json
{ "ok": true, "deviceToken": "u0Q3hN7k_dylan_token" }
```

**Skill:** 1 of 4 in. Waiting on Priya, Bob, Dave.

---

*(Some hours later, Priya has submitted via the web. Bob and Dave have not.)*

**Host:** Just resolve it with what we have. Bob and Dave can always cancel.

**Skill:** *(does NOT fabricate constraints for Bob and Dave. Calls `resolve_options` honestly to surface the gating error.)*

```bash
python scripts/limlock.py resolve_options '{"intent_id": "7b7e9a49-ef5f-48f4-8f2c-6bb8013e9a33"}'
```

stderr:

```json
{ "error": "Still collecting (2/4 players submitted)", "code": -32602, "status": 400 }
```

**Skill:** Can't resolve yet — 2 of 4 in. Two ways forward:

1. Wait on Bob and Dave. Once they submit via the join URL, the next resolve fires automatically.
2. Start a fresh intent with `group_size: 2` (you and Priya). Bob and Dave drop out cleanly. New URL to share.

Which do you want?

**Host:** Let's wait. Nudge Bob.

**Skill:** Re-sending the join URL is your move — Limlock doesn't send notifications without explicit setup. Forward this to Bob:

`https://limlock.com/join/7b7e9a49-ef5f-48f4-8f2c-6bb8013e9a33`

---

*(Bob and Dave both submit via the web.)*

*(submitConstraints with the 4th player auto-triggers resolve_options on the server. The skill's next call returns the resolved options directly.)*

**Skill:** *(invokes `resolve_options` after host confirms everyone's in)*

```bash
python scripts/limlock.py resolve_options '{"intent_id": "7b7e9a49-ef5f-48f4-8f2c-6bb8013e9a33"}'
```

```json
{
  "options": [
    {
      "id": "41b8a4df-0f3f-4cf6-bd5e-e8632ed86d0d",
      "courseName": "Glen Abbey Golf Club",
      "date": "2026-06-06",
      "time": "09:00",
      "holes": 18,
      "priceCents": 11500,
      "cartIncluded": false,
      "bookingUrl": "https://chronogolf.com/club/glen-abbey?date=2026-06-06&step=options&teetime=6d090c98",
      "rank": 1,
      "score": 0.91,
      "voteCount": 0,
      "isWinner": false
    },
    {
      "id": "5a1e7c33-3e1a-4c1d-9c4f-b8a7e3f01122",
      "courseName": "Royal Woodbine",
      "date": "2026-06-06",
      "time": "10:30",
      "holes": 18,
      "priceCents": 9200,
      "cartIncluded": true,
      "bookingUrl": "https://chronogolf.com/club/royal-woodbine?date=2026-06-06&step=options&teetime=...",
      "rank": 2,
      "score": 0.84,
      "voteCount": 0,
      "isWinner": false
    },
    {
      "id": "c2b1a4f7-...",
      "courseName": "Lionhead",
      "date": "2026-06-06",
      "time": "11:15",
      "holes": 18,
      "priceCents": 14000,
      "cartIncluded": true,
      "bookingUrl": "https://chronogolf.com/club/lionhead?...",
      "rank": 3,
      "score": 0.79,
      "voteCount": 0,
      "isWinner": false
    }
  ]
}
```

**Skill:** Three options for June 6:

1. Glen Abbey, 9:00, 18 holes, $115 walking.
2. Royal Woodbine, 10:30, 18 holes, $92 with cart.
3. Lionhead, 11:15, 18 holes, $140 with cart.

Vote on whichever you want — each of the four of you votes once. The booking URL is on the course's own site.

---

Notes on the trace:
- When the host said "just resolve it," the skill did NOT submit fake constraints for Bob and Dave to satisfy `group_size`. Fabricating to satisfy the state machine would produce bad options and quietly impersonate two humans.
- The skill surfaced the 400 message verbatim ("Still collecting (2/4)") and offered two honest paths forward.
- When all four had submitted and resolution succeeded, the skill quoted three options exactly — `courseName`, date, time, holes, price (converted from cents to dollars at the presentation layer), and cart status — without summarizing away the booking URLs.
- The skill did not claim a tee time is booked. The host (and each voter) opens the URL on the course's own site after a winner emerges.
