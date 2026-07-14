"""FastAPI entrypoint: Telegram webhook + Render health check.

Run locally:  uvicorn app.main:app --reload --port 8000
Render runs:  uvicorn app.main:app --host 0.0.0.0 --port $PORT
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from telegram import Update

from app.bot.setup import build_application
from app.config import get_settings

logging.basicConfig(
    format="%(asctime)s %(levelname)s %(name)s: %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

ptb = build_application()


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    await ptb.initialize()
    if settings.webhook_base_url:
        await ptb.bot.set_webhook(
            url=settings.webhook_url,
            secret_token=settings.webhook_secret,
            allowed_updates=["message", "callback_query"],
            drop_pending_updates=True,  # stale commands must not fire after a deploy
        )
        logger.info("Webhook registered: %s", settings.webhook_url)
    else:
        logger.warning(
            "No WEBHOOK_BASE_URL / RENDER_EXTERNAL_URL set — webhook NOT registered. "
            "Fine for local testing of HTTP endpoints only."
        )
    await ptb.start()
    yield
    await ptb.stop()
    await ptb.shutdown()


app = FastAPI(lifespan=lifespan)


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/telegram")
async def telegram_webhook(request: Request):
    # Reject anything that isn't Telegram carrying our secret.
    if (
        request.headers.get("X-Telegram-Bot-Api-Secret-Token")
        != get_settings().webhook_secret
    ):
        logger.warning("Webhook call with bad/missing secret token rejected")
        return Response(status_code=403)
    data = await request.json()
    update = Update.de_json(data, ptb.bot)
    await ptb.update_queue.put(update)
    return Response(status_code=200)  # ack fast; handlers run async off the queue
