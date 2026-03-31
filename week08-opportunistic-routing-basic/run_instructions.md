# Run Instructions — Week 8: Opportunistic Routing

## Prerequisites
- Python 3.10+
- No external packages required (stdlib only)

---

## Step-by-Step Demo (3 Nodes)

Open **three separate terminals** in the `week08-opportunistic-routing-basic/` directory.

### Terminal 1
```bash
python node.py 9000 9001 9002
```
Node A starts, listens on 9000, knows peers at 9001 and 9002.

### Terminal 2
```bash
python node.py 9001 9000 9002
```
Node B starts, listens on 9001, knows peers at 9000 and 9002.

### Terminal 3
```bash
python node.py 9002 9000 9001
```
Node C starts, listens on 9002, knows peers at 9000 and 9001.

---

## Sending a Message

In any terminal, type at the `>` prompt:

```
> Hello from Node A
```

The node queues the message and the forward loop attempts delivery at the next cycle.

---

## Interactive Commands

| Command | Effect |
|---|---|
| `table` | Print current delivery probability table |
| `queue` | List all messages waiting in the local queue |
| `quit` | Shut down the node |

---

## Simulating Node Failure

1. Start all three nodes.
2. Send a few messages from Node A → observe successful delivery.
3. **Stop Node B** (Ctrl+C in Terminal 2).
4. In Terminal 1, type more messages.
5. Watch Node A's probability for port 9001 **decay** after each failed attempt.
6. Once probability drops below `FORWARD_THRESHOLD`, messages queue instead of sending.
7. **Restart Node B** (`python node.py 9001 9000 9002`).
8. Within one `UPDATE_INTERVAL`, Node A detects Node B is back, probability recovers, and queued messages are delivered.

---

## Tuning Experiments

Edit `config.py` to explore different behaviours:

```python
# Very aggressive decay — node gives up quickly
DECAY_FACTOR = 0.5

# Slow recovery — node is cautious about returning peers
BOOST_AMOUNT = 0.05

# Tight threshold — only forward to highly reliable peers
FORWARD_THRESHOLD = 0.7

# Short TTL — drop stale messages fast
MESSAGE_TTL = 15
```

---

## Expected Console Output

```
[09:01:12][NODE 9000] Starting node. Peers: [9001, 9002]
[09:01:12][NODE 9000] DeliveryTable:
  port 9001: 0.50
  port 9002: 0.50
[09:01:12][NODE 9000] 🟢 Listening on port 9000

> Hello from Node A
[09:01:20][NODE 9000] 📤 Queued: "Hello from Node A"
[09:01:22][NODE 9000] ✓ Sent to 9001: "Hello from Node A"  [prob now 0.60]
[09:01:22][NODE 9000] 📊 DeliveryTable:
  port 9001: 0.60
  port 9002: 0.50
```
