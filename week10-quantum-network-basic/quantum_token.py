# token.py
# Week 10 – Quantum-Inspired Networking
#
# Models three quantum-inspired principles in software:
#
#  1. No-Cloning Theorem
#     A quantum state cannot be copied. Here: once a token is consumed (read
#     or sent), it is destroyed. The caller receives the content, not a copy.
#
#  2. State Collapse
#     Observing a quantum system changes it. Here: reading a token's message
#     collapses its state to CONSUMED — it can never be read again.
#
#  3. Decoherence / Expiry
#     Quantum states degrade over time without maintenance. Here: tokens
#     silently expire after TOKEN_EXPIRY seconds — even if never read.

import time
import uuid
from enum import Enum


class TokenState(Enum):
    PENDING   = "PENDING"    # Created, not yet read
    CONSUMED  = "CONSUMED"   # Successfully read (state collapsed)
    EXPIRED   = "EXPIRED"    # Timed out before being read
    DESTROYED = "DESTROYED"  # Explicitly discarded (send failed in strict mode)


class Token:
    """
    A one-time-read message token.

    Once read_token() returns the message, the token transitions to CONSUMED
    and all future read attempts return None.

    Analogy: a sealed envelope that dissolves the moment it is opened.
    """

    def __init__(self, message: str, expiry: float = 30.0):
        self.id        = str(uuid.uuid4())[:8]   # Short unique ID for display
        self.message   = message
        self.expiry    = expiry
        self.created   = time.time()
        self.state     = TokenState.PENDING
        self._consumed_at: float | None = None

    # ─── State transitions ────────────────────────────────────────────────────

    def read_token(self) -> str | None:
        """
        Attempt to read the token.

        Returns the message string on first (and only) successful read.
        Returns None if already consumed, expired, or destroyed.

        Side effect: transitions state to CONSUMED on success.
        """
        if self.state != TokenState.PENDING:
            return None

        if self._is_expired():
            self.state = TokenState.EXPIRED
            return None

        # State collapse — token is now consumed
        self.state = TokenState.CONSUMED
        self._consumed_at = time.time()
        return self.message

    def destroy(self) -> None:
        """Explicitly destroy a token (e.g. after a failed send in strict mode)."""
        if self.state == TokenState.PENDING:
            self.state = TokenState.DESTROYED

    def check_expiry(self) -> bool:
        """
        Update state if token has expired.
        Returns True if now expired, False otherwise.
        """
        if self.state == TokenState.PENDING and self._is_expired():
            self.state = TokenState.EXPIRED
            return True
        return False

    # ─── Queries ─────────────────────────────────────────────────────────────

    def is_valid(self) -> bool:
        """True only if token is still PENDING and not yet expired."""
        self.check_expiry()
        return self.state == TokenState.PENDING

    def age(self) -> float:
        """Seconds since token was created."""
        return time.time() - self.created

    def time_remaining(self) -> float:
        """Seconds until expiry (may be negative if already past)."""
        return self.expiry - self.age()

    # ─── Private ─────────────────────────────────────────────────────────────

    def _is_expired(self) -> bool:
        return self.age() > self.expiry

    # ─── Display ─────────────────────────────────────────────────────────────

    def __str__(self) -> str:
        if self.state == TokenState.PENDING:
            return (f"Token[{self.id}] PENDING  "
                    f"\"{self.message}\"  "
                    f"({self.time_remaining():.1f}s remaining)")
        elif self.state == TokenState.CONSUMED:
            return f"Token[{self.id}] CONSUMED \"{self.message}\""
        elif self.state == TokenState.EXPIRED:
            return f"Token[{self.id}] EXPIRED  \"{self.message}\""
        else:
            return f"Token[{self.id}] DESTROYED"
