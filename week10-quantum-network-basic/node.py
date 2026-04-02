# node.py
# Week 10 – Quantum-Inspired Networking
#
# Nodes exchange one-time-read tokens.
# Each token can be read exactly once — receiving it collapses its state.
# Expired or already-read tokens are silently rejected.
# In strict mode, failed sends destroy the token (no-cloning enforced).
#
# Usage:
#   python node.py [BASE_PORT] [PEER_PORT1] [PEER_PORT2] ...
#
# Examples:
#   python node.py 11000 11001 11002
#   python node.py 11001 11000 11002
#   python node.py 11002 11000 11001

import socket
import threading
import time
import sys
import datetime

import config
from quantum_token import Token, TokenState

# ─── CLI arguments ────────────────────────────────────────────────────────────

BASE_PORT  = int(sys.argv[1]) if len(sys.argv) > 1 else config.BASE_PORT
PEER_PORTS = [int(p) for p in sys.argv[2:]] if len(sys.argv) > 2 else config.PEER_PORTS

# ─── Shared state ─────────────────────────────────────────────────────────────

# Tokens waiting to be forwarded
token_queue: list[Token] = []
queue_lock = threading.Lock()

# History of all tokens this node has ever seen (for audit/display)
token_history: list[Token] = []
history_lock = threading.Lock()

stats = {"sent": 0, "received": 0, "expired": 0, "destroyed": 0, "rejected": 0}

# ─── Logging ─────────────────────────────────────────────────────────────────

def log(msg: str) -> None:
    ts = datetime.datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}][NODE {BASE_PORT}] {msg}")

# ─── Send token ──────────────────────────────────────────────────────────────

def send_token(peer_port: int, token: Token) -> bool:
    """
    Read-and-send: the act of sending consumes the token locally.
    If the send fails in strict mode, the token is destroyed (no-clone).
    """
    # Attempt to read — this collapses the token state
    message = token.read_token()

    if message is None:
        log(f"⚠ Token[{token.id}] could not be read — {token.state.value}, aborting send")
        return False

    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(2)
        s.connect((config.HOST, peer_port))
        # Wire format: "TOKEN:<token_id>:<message>"
        payload = f"TOKEN:{token.id}:{message}"
        s.sendall(payload.encode())
        s.close()

        stats["sent"] += 1
        log(f"📤 Sent Token[{token.id}] → {peer_port}: \"{message}\"  [CONSUMED]")
        return True

    except (ConnectionRefusedError, socket.timeout, OSError):
        # Token was already read (consumed locally) but send failed.
        # In strict mode: destroy it — the message is lost, cannot be re-sent.
        # In lenient mode: re-queue with a new token wrapping the same message.
        if config.STRICT_NO_CLONE:
            token.destroy()
            stats["destroyed"] += 1
            log(f"💥 Send failed — Token[{token.id}] DESTROYED (strict no-clone). "
                f"Message lost: \"{message}\"")
        else:
            # Re-queue as a fresh token (copies message, but original is consumed)
            replacement = Token(message, expiry=config.TOKEN_EXPIRY)
            with queue_lock:
                token_queue.append(replacement)
            with history_lock:
                token_history.append(replacement)
            log(f"↩ Send failed — re-queued as new Token[{replacement.id}] (lenient mode)")

        return False

# ─── Forward loop ─────────────────────────────────────────────────────────────

def forward_loop() -> None:
    while True:
        time.sleep(config.UPDATE_INTERVAL)

        with queue_lock:
            queue_snapshot = list(token_queue)

        for token in queue_snapshot:
            # Check expiry before attempting
            if not token.is_valid():
                with queue_lock:
                    if token in token_queue:
                        token_queue.remove(token)
                if token.state == TokenState.EXPIRED:
                    stats["expired"] += 1
                    log(f"⏰ Token[{token.id}] EXPIRED before delivery: \"{token.message}\"")
                continue

            # Try peers in order — stop at first success
            forwarded = False
            for peer in PEER_PORTS:
                if send_token(peer, token):
                    with queue_lock:
                        if token in token_queue:
                            token_queue.remove(token)
                    forwarded = True
                    break

            # If destroyed in strict mode, remove from queue
            if not forwarded and token.state == TokenState.DESTROYED:
                with queue_lock:
                    if token in token_queue:
                        token_queue.remove(token)

        # Show pending queue summary
        with queue_lock:
            pending = [t for t in token_queue if t.is_valid()]
        if pending:
            log(f"⏳ {len(pending)} token(s) still pending in queue")

# ─── Server: receive tokens ───────────────────────────────────────────────────

def start_server() -> None:
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((config.HOST, BASE_PORT))
    server.listen()
    log(f"🟢 Listening on port {BASE_PORT}")

    while True:
        conn, addr = server.accept()
        raw = conn.recv(config.BUFFER_SIZE).decode().strip()
        conn.close()

        if not raw:
            continue

        # Parse wire format: "TOKEN:<id>:<message>"
        if raw.startswith("TOKEN:"):
            parts = raw.split(":", 2)
            if len(parts) == 3:
                _, token_id, message = parts
            else:
                log(f"⚠ Malformed token from {addr}, ignored")
                stats["rejected"] += 1
                continue
        else:
            # Plain text fallback (e.g. sent from a basic client)
            token_id = "external"
            message  = raw

        # Create a fresh local token — state collapse happens on first read
        token = Token(message, expiry=config.TOKEN_EXPIRY)
        content = token.read_token()   # Immediately collapse (we are the consumer)

        if content:
            stats["received"] += 1
            log(f"📥 Received Token[{token_id}→{token.id}]: \"{content}\"  [CONSUMED]")
            # Do NOT re-queue — this node is the final recipient.
            # (For multi-hop, append to token_queue here instead.)
        else:
            stats["rejected"] += 1
            log(f"⚠ Token[{token_id}] arrived already expired/invalid — rejected")

        with history_lock:
            token_history.append(token)

# ─── Interactive prompt ───────────────────────────────────────────────────────

def input_loop() -> None:
    print(f"\n  Commands:")
    print(f"    <message>  → create a token and queue it for forwarding")
    print(f"    queue      → show pending tokens")
    print(f"    history    → show all tokens this node has seen")
    print(f"    stats      → show counters")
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

        elif text.lower() == "queue":
            with queue_lock:
                pending = [t for t in token_queue if t.is_valid()]
            if pending:
                for t in pending:
                    print(f"  {t}")
            else:
                print("  (no valid tokens in queue)")

        elif text.lower() == "history":
            with history_lock:
                snap = list(token_history)
            if snap:
                for t in snap:
                    print(f"  {t}")
            else:
                print("  (no token history)")

        elif text.lower() == "stats":
            print(f"  Sent: {stats['sent']}  Received: {stats['received']}  "
                  f"Expired: {stats['expired']}  Destroyed: {stats['destroyed']}  "
                  f"Rejected: {stats['rejected']}")

        else:
            token = Token(text, expiry=config.TOKEN_EXPIRY)
            with queue_lock:
                token_queue.append(token)
            with history_lock:
                token_history.append(token)
            log(f"🔐 Created Token[{token.id}]: \"{text}\"  "
                f"(expires in {config.TOKEN_EXPIRY}s)")

# ─── Entry point ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    mode = "STRICT (no-clone)" if config.STRICT_NO_CLONE else "LENIENT (retry)"
    log(f"Starting node. Peers: {PEER_PORTS} | Mode: {mode} | Expiry: {config.TOKEN_EXPIRY}s")

    threading.Thread(target=start_server, daemon=True).start()
    threading.Thread(target=forward_loop, daemon=True).start()

    input_loop()
