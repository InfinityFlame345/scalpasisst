# Deployment — Render (webhook mode)

## 0. Prerequisites

1. Create the bot: message **@BotFather** → `/newbot` → save the token.
2. Get your numeric user ID: message **@userinfobot**.
3. Push this repo to GitHub (private repo; `.env` is git-ignored — keep it that way).

## 1. Local smoke test (before deploying)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m tests.test_stage1          # all PASS expected

# Optional live local test via ngrok:
export TELEGRAM_BOT_TOKEN=... OWNER_TELEGRAM_ID=... TELEGRAM_WEBHOOK_SECRET=local-secret
export WEBHOOK_BASE_URL=https://<your-ngrok-id>.ngrok-free.app
uvicorn app.main:app --port 8000     # ngrok http 8000 in another terminal
```

Message the bot: `/start`, `/scan gold`, `/lock BTC`, `/scan BTC` (blocked), `/killswitch`.

## 2. Deploy on Render

1. Render dashboard → **New → Web Service** → connect the GitHub repo. `render.yaml` is picked up automatically (or set manually: build `pip install -r requirements.txt`, start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, health check path `/health`).
2. Environment tab → add:
   - `TELEGRAM_BOT_TOKEN`
   - `OWNER_TELEGRAM_ID`
   - `TELEGRAM_WEBHOOK_SECRET` (long random string; `openssl rand -hex 32`)
3. Deploy. On boot the app registers the webhook itself using `RENDER_EXTERNAL_URL` — no manual `setWebhook` call needed. Every deploy re-registers with `drop_pending_updates=True` so stale commands never fire after a restart.

## 3. Verify

```bash
curl https://<your-app>.onrender.com/health
curl "https://api.telegram.org/bot<TOKEN>/getWebhookInfo"
```

`getWebhookInfo` should show your `/telegram` URL, `pending_update_count: 0`, and no `last_error_message`. Then run the command checklist from the README test plan, including the second-account silence test.

## 4. Keeping it alive

**Webhook vs polling:** webhook. Polling on Render wastes the web service's request path (Render requires an open HTTP port anyway), reconnects poorly through restarts, and can double-poll during deploy overlap. Webhook + secret-token check is more reliable and gives us `/health` for free.

**Free tier reality:** Render's *own* health check does not prevent free-tier spin-down; only inbound external traffic does. Workaround: a free external pinger (e.g. cron-job.org or UptimeRobot) hitting `https://<your-app>.onrender.com/health` every 10 minutes. This keeps it warm most of the time but Render may still restart instances. **Before Stage 4 (anything with fills, even paper), move to Starter ($7/mo)** — missed/late trade cards invalidate your paper stats.

## 5. Operational notes

- Rotate the bot token via BotFather if it ever leaks; update the env var and redeploy.
- Logs: Render dashboard → Logs. Every non-owner contact attempt is logged at WARNING.
- Rollback: Render keeps previous deploys; "Rollback" re-registers the webhook on boot automatically.
