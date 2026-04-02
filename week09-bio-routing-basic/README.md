# Week 9 – Bio-Inspired Networking (Pheromone Routing)

> **Course**: Python Network Programming 2025  
> **Theme**: Let the network learn its own best paths — like ants do.

---

## The Core Idea

Ants don't have maps. They find the shortest path to food by depositing **pheromone** as they walk. Paths that work get reinforced. Paths that don't get forgotten through **evaporation**. Over time, the colony converges on the best route without any central coordinator.

This lab applies the same logic to network routing:

| Biology | Network |
|---|---|
| Ant deposits pheromone | Successful send → `reinforce()` |
| Path not walked | Failed send → `penalize()` |
| Pheromone evaporates | Every cycle → `decay()` |
| Ants follow strongest trail | Route to highest-pheromone peer |

The result: **no static routing table needed**. Good peers earn their priority through repeated success.

---

## Connection to Week 8

Week 8 used binary probability (0.0–1.0, capped). Week 9 uses **unbounded accumulation with evaporation** — pheromone can grow through repeated success, then naturally fade if a peer goes quiet. This produces more nuanced, emergent behaviour.

| | Week 8 (Probabilistic) | Week 9 (Pheromone) |
|---|---|---|
| Success update | +0.1 (additive, capped at 1.0) | +0.5 (unbounded accumulation) |
| Failure update | ×0.8 (decay) | −0.2 (penalty) |
| Time update | None | ×0.9 every cycle (evaporation) |
| Routing logic | threshold gate | threshold gate + strongest-first |

---

## File Structure

```
week09-bio-routing-basic/
├── config.py             ← All tunable parameters
├── pheromone_table.py    ← ACO-style trail table (thread-safe)
├── node.py               ← Node server + forward loop + interactive prompt
├── README.md
└── docs/
    └── run_instructions.md
```

---

## Quick Start

```bash
# Terminal 1
python node.py 10000 10001 10002

# Terminal 2
python node.py 10001 10000 10002

# Terminal 3
python node.py 10002 10000 10001
```

Then type messages at any `>` prompt.

---

## Key Parameters (`config.py`)

| Parameter | Default | Effect |
|---|---|---|
| `INITIAL_PHEROMONE` | `1.0` | Starting trail strength for each peer |
| `DECAY_FACTOR` | `0.9` | Evaporation rate per cycle (lower = faster forgetting) |
| `REINFORCEMENT` | `0.5` | Pheromone added on successful send |
| `PENALTY` | `0.2` | Pheromone removed on failed send |
| `FORWARD_THRESHOLD` | `0.2` | Minimum trail to qualify as a candidate |
| `UPDATE_INTERVAL` | `5` | Seconds between decay+forward cycles |
| `MESSAGE_TTL` | `60` | Seconds before a queued message expires |

---

## Experiments to Try

### 1 — Watch trails grow
Start 3 nodes, send 10 messages from Node A to B. Type `table` and watch 10001's trail climb.

### 2 — Evaporation in action
Stop sending. Type `table` every 5 seconds. Watch trails shrink toward 0.

### 3 — Failure and recovery
Kill Node B. Keep sending from A. Watch B's trail penalised below threshold → messages queue.
Restart B → trail recovers via reinforcement → queued messages flush.

### 4 — Competing peers
Set one peer to always be available, one intermittently. Over time, the reliable peer accumulates a stronger trail and receives more traffic naturally.

### 5 — Tune decay speed
Set `DECAY_FACTOR = 0.5` — trails evaporate twice as fast. Does the network forget good peers too quickly?

---

## Extension Branches

| Branch | Feature |
|---|---|
| `ext/rtt-reinforcement` | Reinforce proportional to round-trip time (faster = more pheromone) |
| `ext/multi-hop` | Store pheromone for 2-hop paths, not just direct neighbors |
| `ext/plot-trails` | Live matplotlib chart of pheromone trail evolution |

---

## Common Mistakes

| Mistake | Effect | Fix |
|---|---|---|
| Not calling `decay()` | Old paths dominate forever | Always decay every cycle |
| No penalty on failure | Failed peers stay attractive | Call `penalize()` on every send failure |
| Threshold too high | No candidates found even for good peers | Start with 0.2, tune up |
| Threshold too low | Broken peers still forwarded to | Ensure decay eventually drops below threshold |
