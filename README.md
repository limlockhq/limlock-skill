# @limlock/skill

Claude Code Skill for Limlock — coordinate group golf rounds in Ontario.

## What it is

A skill that wraps Limlock's coordination protocol API at `https://api.limlock.com`. Same coordination primitives as the Limlock MCP server and ChatGPT GPT, exposed for any agent that reads the open SKILL.md standard.

v0.1 course inventory is concentrated in Ontario, Canada. Outside Ontario the API returns empty results.

## Install

**Claude Code:**

```
/plugin marketplace add limlockhq/limlock-skill
/plugin install limlock@limlock-skill
```

**Other agents (Cursor, Gemini CLI, Codex CLI, Antigravity):** read `skills/limlock/SKILL.md` directly — it documents the Limlock API endpoints. Any agent with bash + curl can invoke them.

## What it does

Five coordination primitives, all POSTs to `https://api.limlock.com/actions/*`, no authentication:

- `create-intent` — open a shared coordination intent for 1–4 golfers
- `submit-constraints` — record one player's availability and preferences
- `resolve-options` — intersect constraints into ranked tee-time options
- `cast-vote` — record a player's vote on a returned option
- `booking-handoff` — surface the external booking URL for the winning option

The skill enforces the protocol's invariants: Ontario-only, multi-principal discipline (one named participant per submit/vote call), no fabricated tee times or prices, external booking only.

## License

MIT. See `LICENSE`.

## Protocol surface

- Web: https://limlock.com
- Spec: https://limlock.com/spec
- Governance: https://limlock.com/governance
- A2A agent card: https://limlock.com/.well-known/agent-card.json
- MCP server: https://www.npmjs.com/package/@limlock/mcp
- ChatGPT: https://chatgpt.com/g/g-6a04974604f4819190805c77e6031661-limlock
