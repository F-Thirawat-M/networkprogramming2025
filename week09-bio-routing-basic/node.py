# node.py
# Week 9 – Bio-Inspired Networking (Pheromone Routing)
#
# Nodes route messages by following the strongest pheromone trail.
# Successful sends reinforce a trail; failures penalise it; time decays all.
# Over many interactions, the "best" peers emerge automatically — no config needed.
#
# Usage:
#   python node.py [BASE_PORT] [PEER_PORT1] [PEER_PORT2] ...
#
# Examples:
#   python node.py 10000 10001 10002      ← Node A
#   python node.py 10001 10000 10002      ← Node B
#   python node.py 10002 10000 10001      ← Node C

import socket
import threading
import time
import sys
import datetime

import config
from pheromone_table import PheromoneTable

# ─── CLI arguments ────────────────────────────────────────────────────────────

BASE_PORT  = int(sys.argv[1]) if len(sys.argv) > 1 else config.BASE_PORT
PEER_PORTS = [int(p) for p in sys.argv[2:]] if len(sys.argv) > 2 else config.PEER_PORTS

# ─── Shared state ─────────────────────────────────────────────────────────────

pheromone_table = PheromoneTable(
    initial       = config.INITIAL_PHEROMONE,
    decay         = config.DECAY_FACTOR,
    reinforcement = config.REINFORCEMENT,
    penalty       = config.PENALTY,
)

# Each entry: {"text": str, "born": float}
message_queue: list[dict] = []
queue_lock = threading.Lock()

# Simple stats counter
stats = {"sent": 0, "failed": 0, "expired": 0, "queued": 0}

# ─── Logging ─────────────────────────────────────────────────────────────────

def log(msg: str) -> None:
    ts = datetime.datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}][NODE {BASE_PORT}] {msg}")

# ─── Message helpers ─────────────────────────────────────────────────────────

def make_message(text: str) -> dict:
    return {"text": text, "born": time.time()}

def is_expired(msg: dict) -> bool:
    if config.MESSAGE_TTL <= 0:
        return False
    return (time.time() - msg["born"]) > config.MESSAGE_TTL

# ─── Send with pheromone feedback ────────────────────────────────────────────

def send_message(peer_port: int, text: str) -> bool:
    """
    Attempt TCP send to peer_port.
    On success → reinforce trail.
    On failure → penalise trail.
    """
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(2)
        s.connect((config.HOST, peer_port))
        s.sendall(text.encode())
        s.close()

        pheromone_table.reinforce(peer_port)
        stats["sent"] += 1
        level = pheromone_table.get_level(peer_port)
        log(f"🐜 Sent → {peer_port}: \"{text}\"  [trail: {level:.3f} ↑]")
        return True

    except (ConnectionRefusedError, socket.timeout, OSError):
        pheromone_table.penalize(peer_port)
        stats["failed"] += 1
        level = pheromone_table.get_level(peer_port)
        log(f"✗  Failed → {peer_port}  [trail: {level:.3f} ↓]")
        return False

# ─── Forward loop (decay + route) ────────────────────────────────────────────

def forward_loop() -> None:
    """
    Every UPDATE_INTERVAL:
      1. Evaporate all pheromone trails (decay).
      2. Identify candidates above threshold.
      3. Forward queued messages along the strongest trail.
    """
    while True:
        time.sleep(config.UPDATE_INTERVAL)

        # Step 1 — Evaporation
        pheromone_table.decay()

        # Step 2 — Who qualifies?
        candidates = pheromone_table.get_best_candidates(config.FORWARD_THRESHOLD)

        # Step 3 — Attempt delivery
        with queue_lock:
            queue_snapshot = list(message_queue)

        for msg in queue_snapshot:
            if is_expired(msg):
                with queue_lock:
                    if msg in message_queue:
                        message_queue.remove(msg)
                stats["expired"] += 1
                log(f"⏰ Expired, dropped: \"{msg['text']}\"")
                continue

            forwarded = False
            for peer in candidates:
                if send_message(peer, msg["text"]):
                    with queue_lock:
                        if msg in message_queue:
                            message_queue.remove(msg)
                    forwarded = True
                    break

            if not forwarded:
                age = int(time.time() - msg["born"])
                if candidates:
                    log(f"⏳ No successful forward [{age}s old]: \"{msg['text']}\"")
                else:
                    log(f"⏳ No candidates above threshold — message waiting [{age}s old]")

        # Print pheromone state
        log(f"🧪 {pheromone_table}")

# ─── Server: receive messages ─────────────────────────────────────────────────

def start_server() -> None:
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((config.HOST, BASE_PORT))
    server.listen()
    log(f"🟢 Listening on port {BASE_PORT}")

    while True:
        conn, addr = server.accept()
        data = conn.recv(config.BUFFER_SIZE).decode().strip()
        conn.close()

        if not data:
            continue

        log(f"📥 Received from {addr[1]}: \"{data}\"")

        # Store-carry-forward: re-queue for onward routing
        msg = make_message(data)
        with queue_lock:
            message_queue.append(msg)
        stats["queued"] += 1

# ─── Interactive prompt ───────────────────────────────────────────────────────

def input_loop() -> None:
    print(f"\n  Commands:")
    print(f"    <message>  → queue a message for pheromone-guided forwarding")
    print(f"    table      → show current pheromone trails")
    print(f"    queue      → show pending messages")
    print(f"    stats      → show send/fail/expire counters")
    print(f"    quit       → exit\n")

    while True:
        try:
            text = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            break

        if not text:
            continue

        if text.lower() == "quit":
            log("Shutting down.")
            sys.exit(0)

        elif text.lower() == "table":
            print(pheromone_table)

        elif text.lower() == "queue":
            with queue_lock:
                if message_queue:
                    for m in message_queue:
                        age = int(time.time() - m["born"])
                        print(f"  [{age}s] {m['text']}")
                else:
                    print("  (queue empty)")

        elif text.lower() == "stats":
            print(f"  Sent: {stats['sent']}  Failed: {stats['failed']}  "
                  f"Expired: {stats['expired']}  Queued: {stats['queued']}")

        else:
            msg = make_message(text)
            with queue_lock:
                message_queue.append(msg)
            stats["queued"] += 1
            log(f"📤 Queued: \"{text}\"")

# ─── Entry point ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    log(f"Starting node. Peers: {PEER_PORTS}")
    log(f"Decay: {config.DECAY_FACTOR} | Reinforce: {config.REINFORCEMENT} | "
        f"Penalty: {config.PENALTY} | Threshold: {config.FORWARD_THRESHOLD}")

    # Initialise pheromone trails for all known peers
    for peer in PEER_PORTS:
        pheromone_table.add_peer(peer)

    log(f"🧪 {pheromone_table}")

    # Background threads
    threading.Thread(target=start_server, daemon=True).start()
    threading.Thread(target=forward_loop, daemon=True).start()

    # Foreground: interactive
    input_loop()
