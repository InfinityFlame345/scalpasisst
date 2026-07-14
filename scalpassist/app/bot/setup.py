"""Builds the python-telegram-bot Application and registers all handlers."""
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    MessageHandler,
    filters,
)

from app.bot import commands as c
from app.config import get_settings


def build_application() -> Application:
    app = (
        Application.builder()
        .token(get_settings().telegram_bot_token)
        .updater(None)  # webhook mode — we feed updates in ourselves
        .build()
    )

    app.add_handler(CommandHandler("start", c.cmd_start))
    app.add_handler(CommandHandler("help", c.cmd_help))
    app.add_handler(CommandHandler("scan", c.cmd_scan))
    app.add_handler(CommandHandler("status", c.cmd_status))
    app.add_handler(CommandHandler("lock", c.cmd_lock))
    app.add_handler(CommandHandler("unlock", c.cmd_unlock))
    app.add_handler(CommandHandler("killswitch", c.cmd_killswitch))
    app.add_handler(CommandHandler("journal", c.cmd_journal))
    app.add_handler(CommandHandler("report", c.cmd_report))

    app.add_handler(CallbackQueryHandler(c.cb_killswitch, pattern=r"^ks:"))
    # Stage 4: CallbackQueryHandler(cb_trade, pattern=r"^trade:") for ✅/❌ buttons.

    app.add_handler(MessageHandler(filters.PHOTO, c.on_photo))
    app.add_handler(MessageHandler(filters.COMMAND, c.on_unknown))

    return app
