"""Central config. Everything comes from environment variables — never hardcode secrets."""
import os
from dataclasses import dataclass, field


def _require(name: str) -> str:
    val = os.getenv(name)
    if not val:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return val


@dataclass(frozen=True)
class Settings:
    telegram_bot_token: str = field(default_factory=lambda: _require("TELEGRAM_BOT_TOKEN"))
    owner_telegram_id: int = field(default_factory=lambda: int(_require("OWNER_TELEGRAM_ID")))
    webhook_secret: str = field(default_factory=lambda: _require("TELEGRAM_WEBHOOK_SECRET"))
    # Render injects RENDER_EXTERNAL_URL automatically; WEBHOOK_BASE_URL overrides (ngrok etc.)
    webhook_base_url: str = field(
        default_factory=lambda: os.getenv("WEBHOOK_BASE_URL")
        or os.getenv("RENDER_EXTERNAL_URL", "")
    )

    # Stage 2+
    anthropic_api_key: str = field(default_factory=lambda: os.getenv("ANTHROPIC_API_KEY", ""))
    anthropic_model: str = field(default_factory=lambda: os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5"))
    # Stage 3+
    database_path: str = field(default_factory=lambda: os.getenv("DATABASE_PATH", "data/journal.db"))
    # Stage 4+
    risk_pct_per_trade: float = field(default_factory=lambda: float(os.getenv("RISK_PCT_PER_TRADE", "0.75")))
    proposal_expiry_minutes: int = field(default_factory=lambda: int(os.getenv("PROPOSAL_EXPIRY_MINUTES", "3")))
    daily_max_loss_r: float = field(default_factory=lambda: float(os.getenv("DAILY_MAX_LOSS_R", "3.0")))
    # Stage 6 — live execution stays OFF unless explicitly enabled
    live_execution_enabled: bool = field(
        default_factory=lambda: os.getenv("LIVE_EXECUTION_ENABLED", "false").lower() == "true"
    )

    @property
    def webhook_url(self) -> str:
        return f"{self.webhook_base_url.rstrip('/')}/telegram"


_settings: Settings | None = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
