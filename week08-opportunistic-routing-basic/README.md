# Week 8 – Opportunistic Routing (Basic)

> **Course**: Python Network Programming 2025  
> **Theme**: Forward packets based on probability, not certainty.

---

## What This Lab Demonstrates

Classical routing picks a fixed path and follows it. **Opportunistic routing** asks a different question:

> *"Right now, who is the best carrier for this message?"*

Each node maintains a **delivery probability table** — a score per peer reflecting how reliably that peer has been reachable historically. Messages are forwarded only when a peer's score clears a threshold. When no good carrier is available, the message waits in a local queue until a good encounter occurs.

This mirrors real-world **Delay-Tolerant Networks (DTN)**: disaster relief radios, wildlife sensor tags, spacecraft communication — all situations where connectivity is intermittent, not guaranteed.

---

## File Structure

```
week08-opportunistic-routing-basic/
├── config.py           ← All tunable parameters
├── delivery_table.py   ← Delivery probability tracking (thread-safe)
├── node.py             ← Node server + forward loop + interactive prompt
├── README.md
└── docs/
    └── run_instructions.md
```

---

## Quick Start

### Terminal 1 — Node A (port 9000, knows about 9001 and 9002)
```bash
python node.py 9000 9001 9002
```

### Terminal 2 — Node B (port 9001, knows about 9000 and 9002)
```bash
python node.py 9001 9000 9002
```

### Terminal 3 — Node C (port 9002, knows about 9000 and 9001)
```bash
python node.py 9002 9000 9001
```

Then type a message in any terminal and press Enter. The node will try to forward it opportunistically.

---

## Key Parameters (`config.py`)

| Parameter | Default | Meaning |
|---|---|---|
| `FORWARD_THRESHOLD` | `0.5` | Minimum probability to attempt forwarding |
| `UPDATE_INTERVAL` | `5` | Seconds between forwarding attempts |
| `DECAY_FACTOR` | `0.8` | Probability multiplied by this on failure |
| `BOOST_AMOUNT` | `0.1` | Probability increased by this on success |
| `MESSAGE_TTL` | `60` | Seconds before a queued message expires (0 = never) |

---

## What to Observe

1. **Start all three nodes** — probabilities initialise at 0.5.
2. **Type a message** in Node A — it forwards immediately (0.5 ≥ threshold).
3. **Kill Node B** (Ctrl+C) — Node A's probability for 9001 decays on each failure.
4. Watch probability drop below 0.5 → Node A stops forwarding to B, queues the message.
5. **Restart Node B** — probability recovers, message is delivered from queue.
6. Type `table` to inspect live probabilities. Type `queue` to see pending messages.

---

## Extension Branches

| Branch | Feature |
|---|---|
| `ext/dynamic-probabilities` | Probabilities update from encounter history (already built into `delivery_table.py`) |
| `ext/message-ttl` | Messages expire after `MESSAGE_TTL` seconds (already in `node.py`) |
| `ext/logging-stats` | Add CSV logging of delivery attempts for analysis |

---

## Common Mistakes

| Mistake | Effect | Fix |
|---|---|---|
| Ignoring delivery probabilities | Blind forwarding wastes bandwidth | Check threshold before every send |
| Not queuing failed messages | Permanent message loss | Always store on failure |
| No TTL on queued messages | Queue grows forever | Expire old messages |
| Blocking I/O in main thread | Node freezes during sends | Use daemon threads |

---

## Connection to Week 9

Week 9 (Bio-Inspired Networking) extends this idea: instead of a simple decay/boost rule, delivery probabilities are updated using **pheromone-style reinforcement** — the same mathematical framework used to model ant colony path selection. The `DeliveryTable` class is designed to be subclassed for that purpose.
