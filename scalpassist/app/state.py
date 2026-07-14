"""In-memory session state (Stage 1).

Holds the hard-rule enforcement flags: per-instrument locks, the 2-loss auto-lock
counter, and the killswitch/read-only flag.

KNOWN LIMITATION (fixed in Stage 3): this state resets on every restart/deploy.
Stage 3 persists it to SQLite and rehydrates on boot. Until then, treat locks as
best-effort.
"""
from dataclasses import dataclass, field
from datetime import datetime, timezone

MAX_LOSSES_PER_INSTRUMENT = 2


@dataclass
class SessionState:
    killswitch: bool = False                       # True => whole bot read-only
    locked: set[str] = field(default_factory=set)  # instruments locked off
    losses: dict[str, int] = field(default_factory=dict)
    session_date: str = ""                         # UTC date the counters belong to

    def _roll_session(self) -> None:
        """Loss counters and auto-locks are per-session (UTC day for v1)."""
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        if self.session_date != today:
            self.session_date = today
            self.losses.clear()
            # manual locks and killswitch intentionally persist across the roll —
            # only YOU unlock them.

    def is_tradeable(self, symbol: str) -> tuple[bool, str]:
        self._roll_session()
        if self.killswitch:
            return False, "KILLSWITCH ACTIVE — bot is read-only. /killswitch to review."
        if symbol in self.locked:
            return False, f"{symbol} is locked for this session. /unlock {symbol} to override."
        return True, ""

    def lock(self, symbol: str, reason: str = "manual") -> None:
        self.locked.add(symbol)

    def unlock(self, symbol: str) -> bool:
        if symbol in self.locked:
            self.locked.discard(symbol)
            self.losses[symbol] = 0
            return True
        return False

    def record_loss(self, symbol: str) -> bool:
        """Returns True if this loss triggered the 2-loss auto-lock."""
        self._roll_session()
        self.losses[symbol] = self.losses.get(symbol, 0) + 1
        if self.losses[symbol] >= MAX_LOSSES_PER_INSTRUMENT:
            self.lock(symbol, reason="2 losses in session")
            return True
        return False

    def set_killswitch(self, on: bool) -> None:
        self.killswitch = on


STATE = SessionState()
