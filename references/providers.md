# Providers, setup and prices

You need **one** video provider. The studio uses the member's own provider first. With several connected, it uses the cheapest
for that model (the runner asks Pika's free quote API live; other prices are list prices from December 2026).

## Connect one (CLI first, API key as the fallback)

| Provider | CLI (recommended) | API key fallback | Notes |
|---|---|---|---|
| **Higgsfield** | `npm i -g @higgsfield/cli`, then `higgsfield auth login` (browser) | `HF_API_KEY` + `HF_API_SECRET` | pays from your plan's credits |
| **fal** | Windows: `irm https://genmedia.sh/install.ps1 \| iex`; Mac/Linux: `curl -fsSL https://genmedia.sh/install \| sh`; then `genmedia setup` | `FAL_KEY` (https://fal.ai/dashboard/keys) | every model |
| **Pika** | no CLI | `PIKA_API_KEY` (https://dev.pika.art/keys) | usually the cheapest Seedance |
| **kie.ai** | no CLI | `KIE_API_KEY` (https://kie.ai/api-key) | Seedance 2.5 only, through `studio.py kie` |

Keys go in your shell environment or in `.env` inside the skill folder (copy `.env.example`). The scripts never print them.

Pictures: `GEMINI_API_KEY` (Nano Banana 3, also the watch-through check, https://aistudio.google.com/apikey) or `OPENAI_API_KEY`
(GPT Image 2.5). Members with a ChatGPT plan and the Codex CLI can make keyframes through Codex instead of an API key.
Voice: `ELEVENLABS_API_KEY` through ai-voice-audio (optional).

## What a short ad costs (December 2026, USD, check the live price the runner prints)

| Model | Draft (480p), per second | Final, per second |
|---|---|---|
| Seedance 2.5 | Pika about $0.10, kie $0.14, fal about $0.21 | 720p: Pika about $0.24, kie $0.315 |
| Seedance 2.6 | no 480p (2.6 Flash 720p: Pika about $0.08) | 720p: Pika about $0.25, fal about $0.49 |
| Kling 4.5 | $0.066 (Higgsfield $0.049) | 1080p $0.246 |
| Happy Wan | $0.05 | 720p $0.10, 1080p $0.20 |

Keyframes: about $0.04-0.15 each. A 10 s product ad, draft to final, is usually **$2-5** including one retry.

## Codex route (optional)

Members with ChatGPT and the Codex CLI can ask Codex to write the shot prompts or make keyframes
(`codex exec -m <model> "..."`). Everyone else uses the API keys above.
