# config.py
# Week 9 – Bio-Inspired Networking (Pheromone Routing)

HOST = "127.0.0.1"

# Override via CLI: python node.py 10001 10002 10003
BASE_PORT = 10000
PEER_PORTS = [10001, 10002]

BUFFER_SIZE = 1024

# Starting pheromone level for each new peer
INITIAL_PHEROMONE = 1.0

# Decay multiplier applied every UPDATE_INTERVAL (< 1.0 = evaporation)
DECAY_FACTOR = 0.9

# Pheromone added to a peer's trail after a SUCCESSFUL send
REINFORCEMENT = 0.5

# Pheromone subtracted after a FAILED send (penalty)
PENALTY = 0.2

# Minimum pheromone to be considered a forward candidate
FORWARD_THRESHOLD = 0.2

# Seconds between decay + forward cycles
UPDATE_INTERVAL = 5

# Max seconds a message can sit in the queue (0 = never expire)
MESSAGE_TTL = 60
