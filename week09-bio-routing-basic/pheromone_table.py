# pheromone_table.py
# Week 9 – Bio-Inspired Networking
#
# Models pheromone trails as seen in Ant Colony Optimization (ACO).
#
# Biology analogy
# ───────────────
# • Ants deposit pheromone on paths they walk.
# • Good paths (short, successful) accumulate more pheromone.
# • Pheromone evaporates over time → stale paths naturally forgotten.
# • Ants probabilistically prefer higher-pheromone paths.
#
# Network translation
# ───────────────────
# • Pheromone level  = accumulated evidence that a peer is reachable and fast
# • Reinforcement    = deposit after successful send
# • Penalty          = reduce after failed send
# • Decay            = evaporation each cycle (prevents stale dominance)
# • Threshold        = minimum pheromone to qualify as a forwarding candidate

import threading


class PheromoneTable:
    """
    Thread-safe pheromone routing table.

    Each peer port maps to a float pheromone value ≥ 0.
    Higher = more attractive as a forwarding next-hop.
    """

    def __init__(
        self,
        initial: float = 1.0,
        decay: float = 0.9,
        reinforcement: float = 0.5,
        penalty: float = 0.2,
    ):
        self._table: dict[int, float] = {}
        self._lock = threading.Lock()

        self.initial       = initial
        self.decay_factor  = decay
        self.reinforcement = reinforcement
        self.penalty       = penalty

    # ─── Setup ───────────────────────────────────────────────────────────────

    def add_peer(self, peer: int) -> None:
        """Register a peer with the initial pheromone level."""
        with self._lock:
            if peer not in self._table:
                self._table[peer] = self.initial

    # ─── Pheromone updates ────────────────────────────────────────────────────

    def reinforce(self, peer: int, amount: float | None = None) -> None:
        """Deposit pheromone on this peer's trail (successful send)."""
        amount = amount if amount is not None else self.reinforcement
        with self._lock:
            self._table[peer] = self._table.get(peer, 0.0) + amount

    def penalize(self, peer: int, amount: float | None = None) -> None:
        """Reduce pheromone on this peer's trail (failed send)."""
        amount = amount if amount is not None else self.penalty
        with self._lock:
            current = self._table.get(peer, self.initial)
            self._table[peer] = max(0.0, current - amount)

    def decay(self) -> None:
        """
        Evaporate all trails by the decay factor.
        Called once per UPDATE_INTERVAL — mimics pheromone evaporation.
        """
        with self._lock:
            for peer in self._table:
                self._table[peer] = max(0.0, self._table[peer] * self.decay_factor)

    # ─── Forwarding logic ────────────────────────────────────────────────────

    def get_best_candidates(self, threshold: float) -> list[int]:
        """
        Return peers whose pheromone >= threshold, sorted strongest first.
        Mimics ants choosing paths probabilistically biased toward pheromone.
        """
        with self._lock:
            candidates = [
                (peer, pher)
                for peer, pher in self._table.items()
                if pher >= threshold
            ]
        candidates.sort(key=lambda x: x[1], reverse=True)
        return [peer for peer, _ in candidates]

    def get_level(self, peer: int) -> float:
        with self._lock:
            return self._table.get(peer, 0.0)

    # ─── Utility ─────────────────────────────────────────────────────────────

    def snapshot(self) -> dict[int, float]:
        with self._lock:
            return dict(self._table)

    def __str__(self) -> str:
        rows = [
            f"  port {peer}: {level:.3f} {'▓' * int(level * 10)}"
            for peer, level in sorted(self.snapshot().items())
        ]
        return "PheromoneTable:\n" + ("\n".join(rows) if rows else "  (empty)")
