"""All Telegram command handlers.

Stage 1: full command surface with real state management (locks, killswitch,
callback buttons). /scan, /journal, /report reply with honest stubs until their
stage lands — the routing, validation and rule checks they'll sit behind are real.
"""
import logging

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.ext import ContextTypes

from app.bot.auth import owner_only
from app.instruments import INSTRUMENTS, resolve
from app.state import STATE

logger = logging.getLogger(__name__)

HELP_TEXT = (
    "<b>Scalp Assistant</b>\n\n"
    "/scan &lt;instrument&gt; — analyze now (BTC, SOL, GOLD, OIL, YEN, MEME)\n"
    "/status — open positions + P&amp;L + lock state\n"
    "/journal — W/L stats, streaks, grade-vs-outcome\n"
    "/lock &lt;instrument&gt; — lock an instrument off\n"
    "/unlock &lt;instrument&gt; — unlock (also clears its loss counter)\n"
    "/killswitch — flatten everything, go read-only\n"
    "/report daily|weekly — performance report\n\n"
    "Send a chart screenshot (1m + 15m pair) for direct analysis.\n"
    "<i>Nothing executes without your explicit ✅ tap.</i>"
)


@owner_only
async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(HELP_TEXT, parse_mode=ParseMode.HTML)


@owner_only
async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(HELP_TEXT, parse_mode=ParseMode.HTML)


@owner_only
async def cmd_scan(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text(
            "Usage: /scan <instrument>\nKnown: " + ", ".join(INSTRUMENTS)
        )
        return
    inst = resolve(context.args[0])
    if inst is None:
        await update.message.reply_text(
            f"Unknown instrument '{context.args[0]}'. Known: " + ", ".join(INSTRUMENTS)
        )
        return

    ok, reason = STATE.is_tradeable(inst.symbol)
    if not ok:
        await update.message.reply_text(f"🚫 {reason}")
        return

    # Stage 2 wires the LLM analysis engine here.
    await update.message.reply_text(
        f"🔍 {inst.name} ({inst.symbol}) — tradeable, threshold ≥{inst.min_score}.\n"
        "Analysis engine arrives in Stage 2. For now, send a 1m+15m screenshot "
        "pair and I'll acknowledge the pipeline."
    )


@owner_only
async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    STATE._roll_session()
    lines = ["<b>Status</b>"]
    lines.append("🔴 KILLSWITCH: read-only" if STATE.killswitch else "🟢 Active")
    lines.append(
        "Locked: " + (", ".join(sorted(STATE.locked)) if STATE.locked else "none")
    )
    losses = {k: v for k, v in STATE.losses.items() if v > 0}
    if losses:
        lines.append("Session losses: " + ", ".join(f"{k}:{v}/2" for k, v in losses.items()))
    lines.append("\nPositions: none (paper executor arrives in Stage 4)")
    await update.message.reply_text("\n".join(lines), parse_mode=ParseMode.HTML)


@owner_only
async def cmd_lock(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /lock <instrument>")
        return
    inst = resolve(context.args[0])
    if inst is None:
        await update.message.reply_text(f"Unknown instrument '{context.args[0]}'.")
        return
    STATE.lock(inst.symbol)
    await update.message.reply_text(f"🔒 {inst.symbol} locked for this session.")


@owner_only
async def cmd_unlock(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /unlock <instrument>")
        return
    inst = resolve(context.args[0])
    if inst is None:
        await update.message.reply_text(f"Unknown instrument '{context.args[0]}'.")
        return
    if STATE.unlock(inst.symbol):
        await update.message.reply_text(f"🔓 {inst.symbol} unlocked, loss counter reset.")
    else:
        await update.message.reply_text(f"{inst.symbol} wasn't locked.")


@owner_only
async def cmd_killswitch(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if STATE.killswitch:
        kb = InlineKeyboardMarkup([[
            InlineKeyboardButton("🟢 Re-arm bot", callback_data="ks:off"),
            InlineKeyboardButton("Stay read-only", callback_data="ks:cancel"),
        ]])
        await update.message.reply_text("Killswitch is ACTIVE. Re-arm?", reply_markup=kb)
    else:
        kb = InlineKeyboardMarkup([[
            InlineKeyboardButton("🔴 CONFIRM: flatten + read-only", callback_data="ks:on"),
            InlineKeyboardButton("Cancel", callback_data="ks:cancel"),
        ]])
        await update.message.reply_text(
            "⚠️ This flattens all positions and puts the bot in read-only mode.",
            reply_markup=kb,
        )


@owner_only
async def cb_killswitch(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    action = q.data.split(":", 1)[1]
    if action == "on":
        STATE.set_killswitch(True)
        # Stage 4/6: call executor.flatten_all() here.
        await q.edit_message_text("🔴 KILLSWITCH ACTIVE. Bot is read-only. /killswitch to re-arm.")
    elif action == "off":
        STATE.set_killswitch(False)
        await q.edit_message_text("🟢 Bot re-armed.")
    else:
        await q.edit_message_text("Cancelled.")


@owner_only
async def cmd_journal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📓 Journal arrives in Stage 3 (per-instrument W/L, streaks, grade-vs-outcome)."
    )


@owner_only
async def cmd_report(update: Update, context: ContextTypes.DEFAULT_TYPE):
    period = (context.args[0].lower() if context.args else "daily")
    if period not in ("daily", "weekly"):
        await update.message.reply_text("Usage: /report daily|weekly")
        return
    await update.message.reply_text(f"📊 {period.capitalize()} reports arrive in Stage 3.")


@owner_only
async def on_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    n = len(update.message.photo)
    await update.message.reply_text(
        f"📷 Screenshot received ({n} sizes). Vision analysis arrives in Stage 2 — "
        "send the 1m and 15m as two photos in one message or back-to-back."
    )


@owner_only
async def on_unknown(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Unknown command. /help")
