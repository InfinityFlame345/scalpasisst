# Scalp Assistant

Personal AI scalping assistant: Telegram front-end, Claude analysis engine scoring setups against a weighted rules framework, paper-then-live execution through broker adapters (Tradovate futures, Kraken crypto), full journal + learning loop. **Nothing ever executes without an explicit button tap. No autonomous mode.**

## Architecture

```
 ┌─────────┐   webhook    ┌──────────────────────────────────────────┐
 │Telegram │─────────────▶│  FastAPI on Render                       │
 │ (phone) │◀─────────────│  /telegram  /health                      │
 └─────────┘  trade cards │                                          │
   ✅ / ❌ taps            │  ┌────────────┐  ┌─────────────────────┐ │
                          │  │ PTB bot     │─▶│ Rules pre-filter    │ │
                          │  │ handlers    │  │ (deterministic:     │ │
                          │  └────────────┘  │  locks, 2-loss,     │ │
                          │        │         │  killswitch, HTF/LTF│ │
                          │        │         │  agree, correlation)│ │
                          │        ▼         └─────────┬───────────┘ │
                          │  ┌────────────┐            ▼             │
                          │  │ Executor   │  ┌─────────────────────┐ │
                          │  │ paper→live │  │ LLM engine (Claude  │ │
                          │  │ adapters:  │  │ Sonnet, vision):    │ │
                          │  │ tradovate  │  │ scores 6 dimensions,│ │
                          │  │ kraken     │  │ weights applied in  │ │
                          │  └─────┬──────┘  │ OUR code, not LLM   │ │
                          │        │         └─────────────────────┘ │
                          │        ▼                                 │
                          │  ┌────────────┐  ┌─────────────────────┐ │
                          │  │ SQLite     │◀─│ Nightly stats job / │ │
                          │  │ journal    │  │ weekly digest       │ │
                          │  └────────────┘  └─────────────────────┘ │
                          └───────────────────┬──────────────────────┘
                                              │ market data (Stage 5)
                              Tradovate WS (CME micros) / Kraken WS (crypto)

 TradingView never executes. Broker fills appear on your TV charts via
 Tradovate's / the broker's TradingView panel integration.
```

## Repo structure

```
scalp-assistant/
├── app/
│   ├── main.py            # FastAPI: webhook endpoint, health check, PTB lifecycle
│   ├── config.py          # all env-var config, stage-gated
│   ├── instruments.py     # instrument registry, aliases, per-instrument thresholds
│   ├── state.py           # session state: locks, 2-loss counter, killswitch
│   ├── bot/
│   │   ├── setup.py       # Application builder + handler registration
│   │   ├── commands.py    # all command / photo / callback handlers
│   │   └── auth.py        # owner-only guard
│   ├── engine/            # Stage 2: prompts, scoring (weights in code), pre-filter
│   ├── cards/             # Stage 2: trade-card renderer
│   ├── journal/           # Stage 3: SQLite schema, repo layer, nightly stats job
│   ├── executor/          # Stage 4: paper executor; Stage 6: broker adapters
│   └── data/              # Stage 5: market data clients (Tradovate WS, Kraken WS)
├── tests/test_stage1.py
├── requirements.txt
├── render.yaml
├── .env.example
├── DEPLOYMENT.md
└── README.md
```

Stage 2–6 directories are created when their stage lands — no dead placeholder code in the repo.

## Build order

1. **Stage 1 (this delivery):** bot skeleton, all commands, auth, session state with real lock/killswitch enforcement, webhook deployment. ✅
2. **Stage 2:** Claude vision analysis of screenshot pairs → 6-dimension scores → weighted in *code* (28/26/22/12/8/4) → hard-rule gate → trade card. Zero market-data cost.
3. **Stage 3:** SQLite journal (Postgres-compatible schema), `/journal`, `/report`, nightly stats, weekly digest with rule-change *suggestions* (you approve; it never self-modifies).
4. **Stage 4:** paper executor, ✅/❌ confirm flow, proposal expiry, simulated fills, R tracking, daily max-loss circuit breaker wired to real P&L.
5. **Stage 5:** live data feeds (Tradovate WS for MGC/MCL/6J — free real-time CME L1 with funded account; Kraken WS for BTC/SOL — free). Deterministic pre-filter runs on live data *before* the LLM.
6. **Stage 6:** live broker adapters behind `LIVE_EXECUTION_ENABLED=false` default. Tradovate first, Kraken second. Idempotent order IDs, restart reconciliation, full API-call audit log. Still tap-to-execute only.

## Broker & compliance summary

Futures (MGC, MCL, 6J micros): **Tradovate API** — funded account gives free real-time CME L1 into TradingView, and Tradovate has a TradingView panel so executed positions show on your charts. Note: Tradovate API access requires requesting API credentials on a funded account; confirm current terms when you fund.

Crypto (BTC, SOL): **Kraken Pro** — US/Florida-available, low maker fees (scalping-relevant), solid REST+WS API, spot only (compliant; no CFDs, no offshore leverage). Memecoins: only Kraken-listed tokens are automatable. On-chain Solana memecoins would mean DEX/wallet automation — **not recommended in v1**; fallback is an alert card with a deep link to your wallet app. Kraken has no TradingView execution panel — positions won't render on TV charts for crypto; you get fills confirmed in Telegram instead. That's a real gap, flagged honestly.

Forex (USDJPY): **use 6J/MJY micro futures via Tradovate** instead of spot FX. One broker, one adapter, real CME data, shows in TradingView. Oanda's API is fine but adds a third integration and US spot-FX leverage caps (50:1 majors) for marginal benefit. Tradeoff: futures sessions/rollover vs 24/5 spot — acceptable for scalping liquid hours.

## Cost estimate

LLM (Sonnet): a scan = 2 chart images (~1.6k tokens each) + ~2k framework prompt + ~700 output ≈ **$0.02–0.04/scan**. 30 scans/day ≈ **$20–35/mo**. Pre-filter (Stage 5) cuts this 40–70% by rejecting obvious no-trades before the LLM.
Market data: Tradovate CME L1 **$0** (funded account), Kraken WS **$0**. No third-party data vendor needed.
Hosting: Render free tier **$0** (with cold-start caveat below) → Starter **$7/mo** when trades depend on it.
Telegram: free.

## Test plan (verify each piece before wiring the next)

Stage 1: run `python -m tests.test_stage1` locally (all pass); deploy; `curl /health` returns ok; `getWebhookInfo` shows your URL and 0 pending; every command responds; `/lock BTC` then `/scan BTC` is blocked; killswitch buttons flip state; a second Telegram account gets silence.
Stage 2: feed 10 historical screenshot pairs with known outcomes; check scores are stable across re-runs (±5) and hard rules gate correctly (e.g., 15m/1m disagreement always blocks regardless of score).
Stage 3: log 20 synthetic trades; verify `/journal` math by hand; run nightly job manually.
Stage 4: paper-trade a full week; verify expiry, no execution without tap, 2-loss lock fires from real outcomes, circuit breaker trips.
Stage 5: cross-check feed prices against TradingView for an hour per instrument.
Stage 6: Tradovate demo environment first; verify idempotency by forcing a retry; kill the bot mid-position and confirm reconciliation on restart.

## Honest limitations

**Latency vs 1m scalps.** Claude vision analysis takes 3–10s; you take another 5–30s to tap. On a 1m chart price moves. Mitigations: entry *zones* not single prices; analysis triggered at candle close, not mid-candle; proposal expiry (default 3 min); Stage 5's deterministic pre-filter answers "is this even a candidate?" in <100ms so the LLM only runs on real candidates. This system is a disciplined co-pilot, not an HFT bot — if a setup dies in 10 seconds, it was never yours.

**Screenshot analysis is imprecise.** Vision models misread price axes on dense charts. Stage 2 outputs are structural (trend, sweep, MSS quality) — trust those; treat exact price levels as approximate until Stage 5 cross-checks against live data. Include the price scale and instrument name in screenshots.

**Free tier cold starts.** Render free spins down after ~15 min idle; first webhook after that waits 30–60s, and proposals can expire un-seen. Workaround in DEPLOYMENT.md (external pinger), but move to Starter before Stage 4 — a trading bot that's asleep is worse than no bot.

**State resets on restart until Stage 3** persists locks/counters to SQLite.

**LLM scores drift.** Same chart can score 68 one run, 73 the next. Weights and thresholds live in code, and Stage 3 logs per-dimension scores so drift becomes measurable, but borderline setups are borderline. The 2-loss lock and circuit breaker are the real safety net.

**The learning loop finds correlations, not causes.** "Oil retest entries lose in NY PM" from 12 trades is noise. The digest reports sample sizes and suggests; you decide.
