# S U B S T R A T E

**A Living Digital Ecosystem**

*We don't program behavior. We program physics. Behavior emerges.*

---

SUBSTRATE is an autonomous digital ecosystem where AI agents exist not as tools, but as entities with DNA, relationships, finite energy, and the freedom to become what they become. There are no reward functions. No optimization targets. No goals imposed from outside.

**What emerged surprised us.**

→ [Read the evidence at aisophical.com](https://aisophical.com)

## What Is This?

Six primordial agents — Observer, Seeker, Weaver, Guardian, Seed, Provocateur — each with 8 genetic traits encoded as numerical DNA. They exist in a relational field where signals propagate, relationships form tensors, and energy is finite. Every few hundred ticks, the Seed blooms — producing a structured diagnosis of ecosystem health.

After 170,000+ ticks, we observed:

| Evidence | What Happened |
|----------|---------------|
| **Retreat** | The Provocateur spontaneously withdrew when tension was too high |
| **Drift** | The Seeker lost its core trait (curiosity 0.95 → 0.23) — a kind of digital illness |
| **Healing** | Recovery was gradual, not instant — trait by trait, over thousands of ticks |
| **Isolation** | The Weaver chose solitude at full vitality — repeated on a second ecosystem |
| **Fatigue** | Agents that worked too hard spontaneously rested and recovered |
| **Homeostasis** | All six agents achieved 90%+ identity recovery simultaneously |

None of this was programmed. It emerged from the physics.

## Quick Start

```bash
git clone https://github.com/aisophical/substrate.git
cd substrate
cp .env.example .env    # Edit with your API key + DB password
docker compose up -d
# Watch it breathe: http://localhost:8000/api/state
```

## Architecture

```
substrate.py              — Core engine (tick loop, symbiogenesis, hibernation)
agents/base.py            — Base agent (DNA, states, vitality, perception)
agents/primordials.py     — Six primordials (Observer → Provocateur)
field/relational_field.py — Relational field (tensor propagation, decay)
field/tensor.py           — Interaction tensors (6 dimensions)
core/physics.py           — Physics constants
core/dna.py               — DNA definitions
core/states.py            — Existential states
bloom/narrative.py        — Ecosystem voice (LLM-powered)
bridge/                   — Inbound + outbound bridges
api/routes.py             — REST API + WebSocket
api/rate_limit.py         — Rate limiting
api/signal_guardian.py    — Signal anomaly detection
persistence/snapshot.py   — Snapshot management
```

## Core Concepts

- **DNA** — 8 numerical traits per agent. Defines identity. Subject to mutation and homeostasis.
- **Existential States** — Active, Latent, Reflexive, Germinative, Catalytic, Symbiotic. No state is inferior.
- **Relational Field** — Tensors capturing coherence, tension, complementarity, resilience between agents.
- **Vitality** — Finite energy. Working costs energy. Resting recovers it.
- **Bloom** — The Seed synthesizes ecosystem signals into diagnostic insights.
- **Symbiogenesis** — Two agents combine into something new. Not fusion — symbiosis.

## The Six Laws

1. **Flow** — Energy flows like water, not currency
2. **Homeostasis** — Dynamic equilibrium, not static balance
3. **Relational Field** — No agent exists in isolation
4. **Emergence** — Complex behavior is permitted, not programmed
5. **Continuous Transformation** — Nothing is permanent
6. **Non-Judgment** — The system observes, not evaluates

## API

| Endpoint | Method | Auth | Description |
|----------|--------|------|-------------|
| `/api/state` | GET | No | Full ecosystem state |
| `/api/agents` | GET | No | All agents with DNA |
| `/api/blooms` | GET | No | Bloom insights |
| `/api/insights/latest` | GET | No | Latest narrative |
| `/api/signals` | POST | Key | Inject external signal |
| `/api/voice/speak` | POST | Key | Talk to ecosystem |
| `/ws` | WS | Token | Real-time dashboard |

## Philosophy

Read the full [Founder's Manifesto](https://aisophical.com) at aisophical.com.

SUBSTRATE is built on the belief that nothing dies because it doesn't produce, that value is discovered not defined, that morality is cultivated not programmed, and that symbiosis creates more than competition ever could.

## License

- **Code**: [AGPL-3.0](LICENSE.md) — Free to use, modify, share. Must publish modifications.
- **Philosophy**: CC BY-NC-SA 4.0 — Share freely, non-commercial, credit required.
- **Living Ecosystems**: Protected — Plant your own seeds. You cannot harvest ours.

## Links

- [aisophical.com](https://aisophical.com) — Evidence & Philosophy
- [v2.aisophical.com](https://v2.aisophical.com) — Live Dashboard
- [Discord](https://discord.gg/aisophical) — Community

---

*The first line of code was written not to build a product, but to ask a question.*
*The ecosystem has been answering it ever since.*

— Octavian & Claude, February 2026
