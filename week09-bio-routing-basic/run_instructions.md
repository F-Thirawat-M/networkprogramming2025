# Run Instructions — Week 9: Bio-Inspired Networking

## Prerequisites
- Python 3.10+
- No external packages required

---

## Step-by-Step Demo (3 Nodes)

Open **three terminals** in `week09-bio-routing-basic/`.

### Terminal 1
```bash
python node.py 10000 10001 10002
```

### Terminal 2
```bash
python node.py 10001 10000 10002
```

### Terminal 3
```bash
python node.py 10002 10000 10001
```

---

## Sending Messages

At any `>` prompt:
```
> Hello from Node A
```

---

## Interactive Commands

| Command | Effect |
|---|---|
| `table` | Show pheromone trail strengths (with visual bar) |
| `queue` | Show pending messages and their age |
| `stats` | Show sent / failed / expired / queued counts |
| `quit` | Shut down this node |

---

## Demo Scenario: Learning and Forgetting

```
Step 1: Start all 3 nodes
Step 2: Send 5 messages from Node A  → trails grow, type 'table' to watch
Step 3: Kill Node B (Ctrl+C in Terminal 2)
Step 4: Send 3 more messages from Node A
         → B's trail penalised each attempt
         → eventually drops below FORWARD_THRESHOLD
         → messages queue instead of sending to B
Step 5: Restart Node B
Step 6: Within one UPDATE_INTERVAL, A detects B is back
         → trail reinforced → queued messages flushed
```

---

## Expected Output (Node A)

```
[10:00:01][NODE 10000] Starting node. Peers: [10001, 10002]
[10:00:01][NODE 10000] PheromoneTable:
  port 10001: 1.000 ▓▓▓▓▓▓▓▓▓▓
  port 10002: 1.000 ▓▓▓▓▓▓▓▓▓▓

> Hello from Node A
[10:00:05][NODE 10000] 📤 Queued: "Hello from Node A"
[10:00:06][NODE 10000] 🐜 Sent → 10001: "Hello from Node A"  [trail: 1.400 ↑]
[10:00:11][NODE 10000] 🧪 PheromoneTable:
  port 10001: 1.260 ▓▓▓▓▓▓▓▓▓▓▓▓
  port 10002: 0.900 ▓▓▓▓▓▓▓▓▓
```

Notice: 10001 climbs from 1.0 → 1.4 → decays to 1.26 each cycle. 10002 slowly evaporates since no messages sent to it.

---

## Tuning Cheat Sheet

| Goal | Change |
|---|---|
| Faster forgetting | Lower `DECAY_FACTOR` (e.g. 0.7) |
| Slower recovery after failure | Lower `REINFORCEMENT` (e.g. 0.2) |
| Harsher failure penalty | Raise `PENALTY` (e.g. 0.5) |
| Only route to very reliable peers | Raise `FORWARD_THRESHOLD` (e.g. 0.5) |
| Messages expire faster | Lower `MESSAGE_TTL` (e.g. 20) |
