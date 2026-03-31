# config.py
# Week 8 – Opportunistic Routing
# Configuration for all nodes in the simulation

HOST = "127.0.0.1"

# Each node uses a different BASE_PORT when launched.
# Override via command line: python node.py 9001
BASE_PORT = 9000

# Ports of known peers (other nodes to attempt forwarding to)
PEER_PORTS = [9001, 9002]

BUFFER_SIZE = 1024

# Minimum delivery probability required to forward a message
FORWARD_THRESHOLD = 0.5

# How often (seconds) the forward loop checks for candidates
UPDATE_INTERVAL = 5

# Probability decay factor when an encounter FAILS (multiplied each failure)
DECAY_FACTOR = 0.8

# Probability boost when an encounter SUCCEEDS (capped at 1.0)
BOOST_AMOUNT = 0.1

# Maximum time-to-live for a queued message (seconds). 0 = no expiry.
MESSAGE_TTL = 60
