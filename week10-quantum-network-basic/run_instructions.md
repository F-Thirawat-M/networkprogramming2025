# Run Instructions — Week 10: Quantum-Inspired Networking

## Prerequisites
- Python 3.10+
- No external packages required

---

## Step-by-Step Demo (3 Nodes)

Open **three terminals** in `week10-quantum-network-basic/`.

### Terminal 1
```bash
python node.py 11000 11001 11002
```

### Terminal 2
```bash
python node.py 11001 11000 11002
```

### Terminal 3
```bash
python node.py 11002 11000 11001
```

---

## Interactive Commands

| Command | Effect |
|---|---|
| `<message>` | Create a one-time token and queue it |
| `queue` | Show pending tokens (PENDING state only) |
| `history` | Show all tokens ever seen by this node (all states) |
| `stats` | Show sent / received / expired / destroyed / rejected |
| `quit` | Shut down |

---

## Demo Scenario A — Normal delivery

```
1. All 3 nodes running
2. Node A: type "Secret message"
   → Token[xxxx] created (PENDING)
3. Within UPDATE_INTERVAL: Token forwarded to Node B
   → Node A: Token[xxxx] CONSUMED (sent)
   → Node B: Token[xxxx] received, CONSUMED (read)
4. Node A: type 'history'
   → Shows Token[xxxx] CONSUMED
```

---

## Demo Scenario B — Expiry collapse

```
1. Kill all peer nodes (only Node A running)
2. Node A: type "This will expire"
   → Token created, no peers reachable
3. Wait 30 seconds (TOKEN_EXPIRY)
4. Node A: type 'queue'
   → Token is EXPIRED, queue is empty
5. Node A: type 'history'
   → Token[xxxx] EXPIRED  "This will expire"
   Message is permanently gone.
```

---

## Demo Scenario C — Strict no-clone

```
config.py: STRICT_NO_CLONE = True

1. Kill Node B and C
2. Node A: type "Will this survive?"
   → Token queued
3. Forward loop fires:
   → read_token() called — state collapses to CONSUMED
   → send attempt fails
   → Token DESTROYED (message lost)
4. Restart Node B — nothing arrives.
   The message cannot be recovered.
```

---

## Demo Scenario D — Lenient mode comparison

```
config.py: STRICT_NO_CLONE = False

Same steps as C:
   → read_token() collapses original
   → send fails → new Token created with same message
   → re-queued for retry
3. Restart Node B
   → Replacement token eventually delivered
   (Note: this technically "clones" the message — useful but not quantum-safe)
```

---

## Expected Console Output

```
[10:00:01][NODE 11000] Starting node. Peers: [11001, 11002] | Mode: STRICT (no-clone)

> Secret message
[10:00:04][NODE 11000] 🔐 Created Token[a3f1c2b4]: "Secret message"  (expires in 30s)
[10:00:06][NODE 11000] 📤 Sent Token[a3f1c2b4] → 11001: "Secret message"  [CONSUMED]

--- Node 11001 ---
[10:00:06][NODE 11001] 📥 Received Token[a3f1c2b4→9e2d1f3a]: "Secret message"  [CONSUMED]
```
