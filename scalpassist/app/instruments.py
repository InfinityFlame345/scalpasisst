"""Instrument registry. One place to add/alias instruments; every stage reads from here."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Instrument:
    symbol: str          # canonical symbol used everywhere internally
    name: str
    asset_class: str     # "futures" | "crypto" | "fx"
    tier: str            # "primary" | "secondary" | "high_risk"
    min_score: int       # entry threshold (Oil is stricter)
    broker: str          # adapter key, Stage 6
    correlation_group: str | None = None  # never oppose directions within a group


INSTRUMENTS: dict[str, Instrument] = {
    "BTC": Instrument("BTC", "Bitcoin", "crypto", "primary", 70, "kraken", "crypto_majors"),
    "SOL": Instrument("SOL", "Solana", "crypto", "primary", 70, "kraken", "crypto_majors"),
    "MGC": Instrument("MGC", "Micro Gold", "futures", "primary", 70, "tradovate"),
    "MCL": Instrument("MCL", "Micro WTI Oil", "futures", "primary", 75, "tradovate"),  # A-grade only
    "6J":  Instrument("6J", "Yen Futures (micro: MJY)", "futures", "secondary", 70, "tradovate"),
    "MEME": Instrument("MEME", "Memecoin basket", "crypto", "high_risk", 80, "kraken", "crypto_majors"),
}

ALIASES: dict[str, str] = {
    "GOLD": "MGC", "XAU": "MGC", "XAUUSD": "MGC",
    "OIL": "MCL", "WTI": "MCL", "CL": "MCL",
    "YEN": "6J", "USDJPY": "6J", "JPY": "6J", "MJY": "6J",
    "BITCOIN": "BTC", "SOLANA": "SOL",
}


def resolve(user_input: str) -> Instrument | None:
    key = user_input.strip().upper()
    key = ALIASES.get(key, key)
    return INSTRUMENTS.get(key)
