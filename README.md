# @limlock/skill

Claude Code Skill for Limlock — coordinate group golf rounds in Ontario.

## What it is

A skill that wraps Limlock's coordination protocol API at `https://api.limlock.com`. Same coordination primitives as the Limlock MCP server and ChatGPT GPT. Natively installable in Claude Code; readable as a SKILL.md by other Claude Code-compatible agents.

v0.2 ships with a Python helper (`scripts/limlock.py`) handling the API calls, a progressive-disclosure SKILL.md that delegates depth to `details/`, and example traces under `examples/`.

v0.1 course inventory is concentrated in Ontario, Canada. Outside Ontario the API returns empty results.

## Install

**Claude Code:**

```
/plugin marketplace add limlockhq/limlock-skill
/plugin install limlock@limlock-skill
```

**Other agents (Cursor, Gemini CLI, Codex CLI, Antigravity):** read `skills/limlock/SKILL.md` directly — it documents the helper script and the Limlock API. Any agent with bash + Python 3 can invoke `python scripts/limlock.py <method> '<json>'`.

## File map

```
skills/limlock/
├── SKILL.md                       progressive-disclosure top-level
├── scripts/
│   ├── limlock.py                 stdlib-only API helper
│   └── run_solo.py                end-to-end smoke test
├── details/
│   ├── api.md                     endpoint reference
│   ├── multi-principal.md         discipline for 2–4 participants
│   ├── errors.md                  HTTP / JSON-RPC code map + recovery
│   └── voice.md                   voice rules
└── examples/
    ├── solo-trace.md              solo round transcript
    └── group-trace.md             foursome with "Still collecting" 400
```

## What it does

Five coordination primitives, all POSTs to `https://api.limlock.com/actions/*`, no authentication:

- `create_intent` — open a shared coordination intent for 1–4 golfers
- `submit_constraints` — record one player's availability and preferences
- `resolve_options` — intersect constraints into ranked tee-time options
- `cast_vote` — record a player's vote on a returned option
- `booking_handoff` — surface the external booking URL for the winning option

The skill enforces the protocol's invariants: Ontario-only, multi-principal discipline (one named participant per submit/vote call), no fabricated tee times or prices, external booking only.

## License

MIT. See `LICENSE`.

## Protocol surface

- Web: https://limlock.com
- Spec: https://limlock.com/spec
- Governance: https://limlock.com/governance
- Privacy: https://limlock.com/privacy
- Terms: https://limlock.com/terms
- A2A agent card: https://limlock.com/.well-known/agent-card.json
- MCP server: https://www.npmjs.com/package/@limlock/mcp
- ChatGPT: https://chatgpt.com/g/g-6a04974604f4819190805c77e6031661-limlock
