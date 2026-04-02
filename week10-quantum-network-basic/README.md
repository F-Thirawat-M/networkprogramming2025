# Week 10 – Quantum-Inspired Networking (Conceptual)

> **Course**: Python Network Programming 2025  
> **Theme**: Messages that can only be read once — and cease to exist after.

---

## The Core Idea

Real quantum networks use physics to enforce communication rules that are impossible to violate. We can't simulate the physics — but we *can* simulate the **behavior** in software, and reason about why these constraints matter for security.

Three quantum principles modelled here:

| Quantum Principle | What it means | This simulation |
|---|---|---|
| **No-Cloning Theorem** | A quantum state cannot be copied | A token's message is destroyed when sent; it cannot be forwarded again |
| **State Collapse** | Observing a system changes its state | Calling `read_token()` permanently marks it CONSUMED |
| **Decoherence** | Quantum states decay without maintenance | Tokens expire after `TOKEN_EXPIRY` seconds regardless of use |

---

## Connection to Previous Weeks

| Week | Core mechanism | Update rule |
|---|---|---|
| 8 | Delivery probability | Boost / decay per send outcome |
| 9 | Pheromone trails | Reinforce / evaporate over time |
| **10** | **Token state** | **Collapse on read — permanent, irreversible** |

The progression: routing became *adaptive* (W8) → *emergent* (W9) → *ephemeral* (W10).

---

## Token State Machine

```
  Created
     │
     ▼
  PENDING ──────────────── age > TOKEN_EXPIRY ──► EXPIRED
     │
     │  read_token() called
     ▼
  CONSUMED  (message returned, token gone)

  PENDING ──── send fails + STRICT_NO_CLONE=True ──► DESTROYED
```

Once a token leaves PENDING, it **cannot return**. There is no undo.

---

## File Structure

```
week10-quantum-network-basic/
├── config.py       ← Parameters including STRICT_NO_CLONE and TOKEN_EXPIRY
├── token.py        ← Token class with state machine (PENDING/CONSUMED/EXPIRED/DESTROYED)
├── node.py         ← Node server + forward loop + interactive prompt
├── README.md
└── docs/
    └── run_instructions.md
```

---

## Quick Start

```bash
# Terminal 1
python node.py 11000 11001 11002

# Terminal 2
python node.py 11001 11000 11002

# Terminal 3
python node.py 11002 11000 11001
```

Type a message at any `>` prompt. A token is created and forwarded to the first reachable peer.

---

## Key Parameters (`config.py`)

| Parameter | Default | Effect |
|---|---|---|
| `TOKEN_EXPIRY` | `30` | Seconds before an unread token expires |
| `UPDATE_INTERVAL` | `5` | Seconds between forward attempts |
| `STRICT_NO_CLONE` | `True` | If True: failed sends destroy the token. If False: re-queued as new token |

---

## Experiments to Try

### 1 — One-time read
Create a token in Node A. Let it reach Node B. Try forwarding the same token again → it's already CONSUMED.

### 2 — Expiry collapse
Create a token. Wait longer than `TOKEN_EXPIRY` without any peers running. Token state → EXPIRED. Message is gone.

### 3 — Strict vs lenient
Set `STRICT_NO_CLONE = True`, kill all peers, create a token → it is DESTROYED on failed send. Message is permanently lost.  
Set `STRICT_NO_CLONE = False` → it is re-queued as a new token until a peer comes back.

### 4 — Token history audit
Type `history` to see every token this node has ever seen, with its final state. This is your audit trail.

---

## Common Mistakes

| Mistake | Effect |
|---|---|
| Re-reading a consumed token | Returns None — state collapse is permanent |
| Not checking `is_valid()` before sending | May attempt to send an expired token |
| Assuming strict mode is always safer | Lost messages have cost too — choose based on use case |

---

## Extension Branches

| Branch | Feature |
|---|---|
| `ext/expiry-per-token` | Each token has individually configurable TTL |
| `ext/multi-hop` | Token forwarded through chain before final consumption |
| `ext/log-visualizer` | Plot token state transitions as a timeline |
