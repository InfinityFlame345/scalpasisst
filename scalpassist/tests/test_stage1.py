"""Stage 1 smoke tests. Run: pytest tests/ (needs pytest; or run directly: python -m tests.test_stage1)

Set dummy env vars so config loads without a real token.
"""
import os

os.environ.setdefault("TELEGRAM_BOT_TOKEN", "123456:TEST")
os.environ.setdefault("OWNER_TELEGRAM_ID", "1")
os.environ.setdefault("TELEGRAM_WEBHOOK_SECRET", "test-secret")

from app.instruments import resolve  # noqa: E402
from app.state import SessionState  # noqa: E402


def test_instrument_aliases():
    assert resolve("gold").symbol == "MGC"
    assert resolve("OIL").symbol == "MCL"
    assert resolve("usdjpy").symbol == "6J"
    assert resolve("btc").symbol == "BTC"
    assert resolve("doge-nonsense") is None


def test_oil_stricter_threshold():
    assert resolve("OIL").min_score == 75
    assert resolve("BTC").min_score == 70


def test_two_loss_lock():
    s = SessionState()
    assert s.record_loss("BTC") is False
    assert s.record_loss("BTC") is True          # 2nd loss auto-locks
    ok, reason = s.is_tradeable("BTC")
    assert not ok and "locked" in reason


def test_unlock_resets_counter():
    s = SessionState()
    s.record_loss("SOL"); s.record_loss("SOL")
    assert s.unlock("SOL")
    ok, _ = s.is_tradeable("SOL")
    assert ok
    assert s.record_loss("SOL") is False  # counter restarted


def test_killswitch_blocks_everything():
    s = SessionState()
    s.set_killswitch(True)
    for sym in ("BTC", "MGC", "MCL"):
        ok, reason = s.is_tradeable(sym)
        assert not ok and "KILLSWITCH" in reason


def test_handlers_register():
    from app.bot.setup import build_application
    app = build_application()
    names = set()
    for group in app.handlers.values():
        for h in group:
            cb = getattr(h, "callback", None)
            if cb is not None:
                names.add(cb.__name__)
    for expected in ("cmd_scan", "cmd_status", "cmd_killswitch", "cb_killswitch", "on_photo"):
        assert expected in names, f"missing handler {expected}"


if __name__ == "__main__":
    for fn in list(globals().values()):
        if callable(fn) and getattr(fn, "__name__", "").startswith("test_"):
            fn()
            print(f"PASS {fn.__name__}")
    print("All Stage 1 tests passed.")
