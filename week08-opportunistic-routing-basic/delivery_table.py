# delivery_table.py
# Week 8 – Opportunistic Routing
#
# Maintains per-peer delivery probability estimates.
# Probabilities are updated dynamically based on encounter outcomes.

import time
import threading


class DeliveryTable:
    """
    Tracks delivery probability for each known peer.

    Probability range: 0.0 (never reachable) → 1.0 (always reachable)

    Design notes
    ────────────
    • Thread-safe: all public methods acquire a lock.
    • Dynamic: probabilities decay on failure, boost on success.
    • Iterable: snapshot() returns a plain dict for safe iteration outside.
    """

    def __init__(self, decay: float = 0.8, boost: float = 0.1):
        """
        Args:
            decay:  Multiplicative factor applied on send failure  (e.g. 0.8)
            boost:  Additive increment applied on send success     (e.g. 0.1)
        """
        self._table: dict[int, float] = {}   # {peer_port: probability}
        self._lock = threading.Lock()
        self.decay = decay
        self.boost = boost

    # ─── Core operations ──────────────────────────────────────────────────────

    def update_probability(self, peer: int, prob: float) -> None:
        """Directly set the delivery probability for a peer (clamped 0–1)."""
        with self._lock:
            self._table[peer] = max(0.0, min(1.0, prob))

    def get_probability(self, peer: int) -> float:
        """Return current delivery probability for a peer (0.0 if unknown)."""
        with self._lock:
            return self._table.get(peer, 0.0)

    # ─── Dynamic update helpers ───────────────────────────────────────────────

    def record_success(self, peer: int) -> None:
        """Called after a successful send → raise probability toward 1.0."""
        with self._lock:
            current = self._table.get(peer, 0.0)
            self._table[peer] = min(1.0, current + self.boost)

    def record_failure(self, peer: int) -> None:
        """Called after a failed send → decay probability toward 0.0."""
        with self._lock:
            current = self._table.get(peer, 0.5)
            self._table[peer] = max(0.0, current * self.decay)

    # ─── Forwarding helpers ───────────────────────────────────────────────────

    def get_best_candidates(self, threshold: float) -> list[int]:
        """
        Return list of peer ports whose probability >= threshold,
        sorted best-first (highest probability first).
        """
        with self._lock:
            candidates = [
                (peer, prob)
                for peer, prob in self._table.items()
                if prob >= threshold
            ]
        candidates.sort(key=lambda x: x[1], reverse=True)
        return [peer for peer, _ in candidates]

    # ─── Utility ─────────────────────────────────────────────────────────────

    def snapshot(self) -> dict[int, float]:
        """Return a copy of the full table (safe for printing/logging)."""
        with self._lock:
            return dict(self._table)

    def __str__(self) -> str:
        rows = [
            f"  port {peer}: {prob:.2f}"
            for peer, prob in sorted(self.snapshot().items())
        ]
        return "DeliveryTable:\n" + ("\n".join(rows) if rows else "  (empty)")
