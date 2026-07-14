"""Single-owner auth. Anyone who isn't you is silently ignored (and logged).

A trading bot must never respond to strangers — silence leaks less than a
'not authorized' reply.
"""
import functools
import logging

from telegram import Update
from telegram.ext import ContextTypes

from app.config import get_settings

logger = logging.getLogger(__name__)


def owner_only(handler):
    @functools.wraps(handler)
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE):
        user = update.effective_user
        if user is None or user.id != get_settings().owner_telegram_id:
            uid = user.id if user else "unknown"
            logger.warning("Ignored message from non-owner user id=%s", uid)
            return
        return await handler(update, context)

    return wrapper
