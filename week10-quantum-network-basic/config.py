# config.py
# Week 10 – Quantum-Inspired Networking

HOST = "127.0.0.1"

# Override via CLI: python node.py 11001 11002 11003
BASE_PORT  = 11000
PEER_PORTS = [11001, 11002]

BUFFER_SIZE = 1024

# Seconds before an unread token is considered expired (state collapsed to null)
TOKEN_EXPIRY = 30

# Seconds between forwarding attempts
UPDATE_INTERVAL = 5

# If True: a token that fails to deliver is destroyed (no-cloning enforced strictly)
# If False: failed tokens are re-queued for retry (more lenient simulation)
STRICT_NO_CLONE = True
