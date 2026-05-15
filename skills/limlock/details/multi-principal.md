# Multi-principal discipline

Limlock coordinates 2–4 distinct humans. Each `submit_constraints` call represents one named participant. Each `cast_vote` call represents one named participant on one option. The rules below stop the skill from quietly impersonating someone who hasn't spoken.

## One constraint per named participant

Every `submit_constraints` call must correspond to a named human whose availability you have heard directly — either in this chat or via the join URL.

**Good:**

> *Priya (in chat):* "I can do Saturday morning or Sunday after 2pm."
>
> → `submit_constraints` with `player_name: "Priya"` and those windows.

**Bad:**

> *Host:* "Bob is flexible, just put him in."
>
> → Do NOT `submit_constraints` for Bob. "Flexible" from a third party is not an availability statement and is not authorization.

The right response to the bad case: ask the host to share the `joinUrl` with Bob (he submits via the web), or — if Bob has authorized specific approximate windows through the host — state that explicitly to the user before calling:

> *You:* "I'll record Bob's windows as 'all day Saturday' per the message you just sent. Confirm?"

Wait for confirmation. The transcript record matters: if Bob later disputes, the conversation should show he was named and his windows were stated, even if he was relayed by the host.

## Roster maintenance

Track who has submitted vs. who is outstanding. The intent's `group_size` is the denominator. After each `submit_constraints`, surface progress to the host:

> *You:* "3 of 4 in. Waiting on Dave."

This makes the "Still collecting" 400 (below) un-surprising when it fires.

## Recovering from "Still collecting" 400

If you call `resolve_options` before every participant has submitted, the API returns:

```json
{
  "error": "Still collecting (2/4 players submitted)",
  "code": -32602,
  "status": 400
}
```

The helper raises `LimlockError(status=400, code=-32602, message="Still collecting (2/4 players submitted)")`.

**Recovery pattern:**

1. **Do not retry.** State will not change without a new `submit_constraints` write.
2. Surface the count to the host: "2 of 4 in. Still waiting on the other two."
3. Resume waiting. The next `submit_constraints` may auto-trigger resolution on the server (when count reaches `group_size`); if not, retry `resolve_options` once the host says everyone has submitted.

If the host explicitly asks to resolve with fewer participants — e.g., "just resolve with the two of us, Bob and Dave can't make it" — the right answer is **not** to call `resolve_options` and pretend. The intent's `group_size` is the contract. Two options:

- Ask the host to start a fresh intent with the smaller `group_size`. Cleaner.
- Mention that re-creating with `group_size: 2` would let resolution proceed immediately, and offer to do that.

Never fabricate constraints for absent participants to satisfy the count.

## Voting discipline

Each `cast_vote` is one participant's vote on one returned option ID. Pass the `device_token` returned by that participant's `submit_constraints` call. Voting closes when every named participant has voted; ties stay open (the group is expected to coordinate offline in the rare tie case — surface this if it happens, don't auto-resolve).

If a participant changes their mind, votes are immutable per `(intent_id, player_name)`. They cannot re-vote. If recovery is genuinely needed (wrong option voted, etc.), the right move is `booking_handoff` to see current state and either accept the existing winner or start a new intent.

## Edit-to-retry on constraints

If `resolve_options` returns zero options (no tee times matched the joint constraints), participants can `submit_constraints` again with the same `player_name` and their `deviceToken` to widen their windows. The intent's status returns to `collecting` if all participants resubmit, or stays in `voting` with new options if some do. Don't construct this manually — surface the empty result to the group and let them volunteer wider windows.
