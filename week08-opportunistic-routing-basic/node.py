# node.py
# Week 8 – Opportunistic Routing
#
# Each instance of this script IS one network node.
# Launch multiple nodes on different ports to simulate a mobile ad-hoc network.
#
# Usage:
#   python node.py [BASE_PORT] [PEER_PORT1] [PEER_PORT2] ...
#
# Examples:
#   python node.py 9000 9001 9002      ← Node A (knows about B and C)
#   python node.py 9001 9000 9002      ← Node B
#   python node.py 9002 9000 9001      ← Node C

import socket
import threading
import time
import sys
import datetime

import config
from delivery_table import DeliveryTable

# ─── Parse CLI arguments ──────────────────────────────────────────────────────

BASE_PORT  = int(sys.argv[1]) if len(sys.argv) > 1 else config.BASE_PORT
PEER_PORTS = [int(p) for p in sys.argv[2:]] if len(sys.argv) > 2 else config.PEER_PORTS

# ─── Shared state ─────────────────────────────────────────────────────────────

delivery_table = DeliveryTable(
    decay=config.DECAY_FACTOR,
    boost=config.BOOST_AMOUNT,
)

# Each entry: {"text": str, "born": float, "id": str}
message_queue: list[dict] = []
queue_lock = threading.Lock()

# ─── Logging helper ──────────────────────────────────────────────────────────

def log(msg: str) -> None:
    ts = datetime.datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}][NODE {BASE_PORT}] {msg}")

# ─── Message helpers ─────────────────────────────────────────────────────────

def make_message(text: str) -> dict:
    return {
        "text": text,
        "born": time.time(),
        "id": f"{BASE_PORT}-{int(time.time()*1000)}"
    }

def is_expired(msg: dict) -> bool:
    if config.MESSAGE_TTL <= 0:
        return False
    return (time.time() - msg["born"]) > config.MESSAGE_TTL

# ─── Send to one peer ────────────────────────────────────────────────────────

def send_message(peer_port: int, text: str) -> bool:
    """
    Attempt a TCP send to peer_port.
    Returns True on success, False on failure.
    Updates delivery_table accordingly.
    """
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(2)
        s.connect((config.HOST, peer_port))
        s.sendall(text.encode())
        s.close()
        delivery_table.record_success(peer_port)
        log(f"✓ Sent to {peer_port}: \"{text}\"  "
            f"[prob now {delivery_table.get_probability(peer_port):.2f}]")
        return True
    except (ConnectionRefusedError, socket.timeout, OSError):
        delivery_table.record_failure(peer_port)
        log(f"✗ Failed to reach {peer_port}  "
            f"[prob now {delivery_table.get_probability(peer_port):.2f}]")
        return False

# ─── Opportunistic forward loop ──────────────────────────────────────────────

def forward_loop() -> None:
    """
    Periodically check the message queue.
    For each queued message, try to forward it to the best available peer.
    Messages that exceed MESSAGE_TTL are dropped.
    """
    while True:
        time.sleep(config.UPDATE_INTERVAL)

        candidates = delivery_table.get_best_candidates(config.FORWARD_THRESHOLD)

        with queue_lock:
            queue_snapshot = list(message_queue)

        for msg in queue_snapshot:
            # Drop expired messages
            if is_expired(msg):
                with queue_lock:
                    if msg in message_queue:
                        message_queue.remove(msg)
                log(f"⏰ TTL expired, dropped: \"{msg['text']}\"")
                continue

            # Try each candidate (best probability first)
            forwarded = False
            for peer in candidates:
                if send_message(peer, msg["text"]):
                    with queue_lock:
                        if msg in message_queue:
                            message_queue.remove(msg)
                    forwarded = True
                    break

            if not forwarded and candidates:
                log(f"⏳ Still queued (no successful forward): \"{msg['text']}\"")

        # Print delivery table state every cycle
        log(f"📊 {delivery_table}")

# ─── Server: receive incoming messages ───────────────────────────────────────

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

        # Re-queue received message for further forwarding (store-carry-forward)
        msg = make_message(data)
        with queue_lock:
            message_queue.append(msg)

# ─── Interactive prompt ───────────────────────────────────────────────────────

def input_loop() -> None:
    """Allow the user to type messages to inject into the queue."""
    print(f"\n  Type a message and press Enter to queue it for opportunistic forwarding.")
    print(f"  Type 'table' to see delivery probabilities.")
    print(f"  Type 'queue' to see pending messages.")
    print(f"  Type 'quit' to exit.\n")

    while True:
        try:
            text = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            break

        if not text:
            continue
        elif text.lower() == "quit":
            log("Shutting down.")
            sys.exit(0)
        elif text.lower() == "table":
            print(delivery_table)
        elif text.lower() == "queue":
            with queue_lock:
                if message_queue:
                    for m in message_queue:
                        age = int(time.time() - m["born"])
                        print(f"  [{age}s old] {m['text']}")
                else:
                    print("  (queue is empty)")
        else:
            msg = make_message(text)
            with queue_lock:
                message_queue.append(msg)
            log(f"📤 Queued: \"{text}\"  (will forward opportunistically)")

# ─── Entry point ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    log(f"Starting node. Peers: {PEER_PORTS}")
    log(f"Forward threshold: {config.FORWARD_THRESHOLD} | TTL: {config.MESSAGE_TTL}s | Interval: {config.UPDATE_INTERVAL}s")

    # Initialise delivery table with a neutral starting probability for each peer
    for peer in PEER_PORTS:
        delivery_table.update_probability(peer, 0.5)
    log(f"📊 {delivery_table}")

    # Background threads
    threading.Thread(target=start_server, daemon=True).start()
    threading.Thread(target=forward_loop, daemon=True).start()

    # Foreground: interactive input
    input_loop()
