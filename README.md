# AI Ad Studio: a Claude Code skill

**One short video ad for your product, made the way an ad agency makes it.**

Claude acts as your creative director. It asks what a pro asks (product, audience, offer, platform, goal, hook), makes the
calls a pro makes and tells you why in one line, and stops for your OK at every step before anything costs money:
brief → concept → script and shots → keyframes → video draft → edit → final. Before it shows you a cut, it checks it
against a pro checklist: the hook in the first 2 seconds, text clear of the platform's buttons, the CTA on the end card,
aspect ratio and length for the platform, loudness, and a watch-through for AI faults.

## At a glance

- **What it makes:** one finished short video ad (MP4, 6-30 s), vertical 9:16 first (Reels, TikTok, Shorts, Stories), or 4:5 feed and 16:9 YouTube; with on-screen hook lines, a brand end card with your CTA, and a checklist report.
- **Good for:** a product hero ad, a UGC or testimonial ad, a before/after, a sale or launch offer, an app ad.
- **Models and tools:** Seedance 2.6 (2.5 for cheap 480p drafts), Kling 4.5 and Happy Wan for the video; Nano Banana 3 or GPT Image 2.5 for keyframes from your own product photos; ffmpeg for the edit; Gemini Helium for the watch-through.
- **What you need:** Python 3, ffmpeg, Node 18+, one video provider (fal, Pika, Higgsfield or kie.ai), a Gemini key for keyframes and checks, and the seedance skill (or kling / happy-wan / the video pack). `scripts/studio.py doctor` tells you what's missing.
- **Cost:** a 10 s draft at 480p is about $1-2 (our test ad: $1.16 in total); a final at 720p or 1080p about $2-5. The price is always shown before anything is paid.
- **Time:** about 20-40 minutes with your approvals; each video draft takes a few minutes.
- **Works with:** brand-kit, storyboard-studio, nano-banano-pro, gpt2-image, seedance, kling, happy-wan, ai-voice-audio, ultimate-subs-maker, ai-video-titles, edit-director, ai-video-analyzer, social-media-publisher. It hands each craft step to the skill that owns it, when you have it installed.
- **Voice check:** before a voice-over is mixed or rendered, the voice is heard back and compared with the script (the shared Sparta voice check): a table of written / heard / fix, retakes of only the failing lines, and fixes saved to your pronunciation list for next time. Uses your ElevenLabs key (Scribe) or your Gemini key, under $0.01 a film.
- **Install:** Members: copy the install prompt from the skill's page at guyaga.club. Or by hand: `git clone https://github.com/guyaga/10d10s-bonus-ai-ad-studio ~/.claude/skills/ai-ad-studio`

## What you need

- **Claude Code**, **Python 3.9+**, **ffmpeg**, **Node 18+**.
- **One video provider.** The studio uses the one you have; with several, the cheapest for the model. CLI login is easiest:

  | Provider | Connect | Notes |
  |---|---|---|
  | Higgsfield | `npm i -g @higgsfield/cli`, then `higgsfield auth login` | pays from your plan's credits |
  | fal | `irm https://genmedia.sh/install.ps1 \| iex` (Windows) or `curl -fsSL https://genmedia.sh/install \| sh`, then `genmedia setup`; or a `FAL_KEY` | every model |
  | Pika | a `PIKA_API_KEY` (no CLI) | usually the cheapest Seedance |
  | kie.ai | a `KIE_API_KEY` | Seedance 2.5 only |

- **Keys:** `GEMINI_API_KEY` (free tier at https://aistudio.google.com/apikey) for keyframes and the watch-through. Optional: `OPENAI_API_KEY` for GPT Image 2.5, `ELEVENLABS_API_KEY` for voice and music through ai-voice-audio. Put keys in your environment or in `.env` in the skill folder (copy `.env.example`).
- **Skills it hands work to:** at least **seedance** (video). Recommended: **nano-banano-pro** (keyframes) and **ai-video-analyzer** (the watch-through). The rest add voice, captions, designed titles and boards when you want them.
- **Your brand:** if you use **brand-kit**, the studio reads your colours, fonts and logo. If not, two colours and a logo file are enough.

## Install

Paste this into Claude Code:

```
Install the AI Ad Studio skill: clone https://github.com/guyaga/10d10s-bonus-ai-ad-studio into ~/.claude/skills/ai-ad-studio
(if the folder exists, run git pull there instead). It hands the video to the seedance skill: if
~/.claude/skills/seedance is missing, clone https://github.com/guyaga/seedance there. Also install, if missing,
https://github.com/guyaga/10d10s-day01-image-generation into ~/.claude/skills/nano-banano-pro and
https://github.com/guyaga/10d10s-day02-video-analyzer into ~/.claude/skills/ai-video-analyzer. Then run
python ~/.claude/skills/ai-ad-studio/scripts/studio.py doctor and tell me in plain words what is connected and what I
still need to do.
```

Installed the first version? `git pull` in the skill folder is enough. Your kie.ai key still works (`studio.py kie`),
and the titles-first flow with ai-video-titles is now the titles check (`references/titles-gate.md`).

## First requests to try

- "Make me a 10-second Reels ad for my product. Here's a photo." (then answer the questions)
- "I sell a teeth-whitening kit. Make a before/after ad for TikTok, draft only."
- "UGC-style ad in Hebrew for my app: a young woman tells the camera why she switched. Show me three concepts first."
- "Launch-week offer ad for my candle shop, 4:5 for the Instagram feed, using my brand kit."
- "Check this ad against the pro checklist before I post it." (`studio.py check` on any MP4)

## How it works

| Stop | What happens | You approve |
|---|---|---|
| 1 Brief | the opening questions, then `studio.py plan`: platform spec, length, model, draft price, each with a reason | the brief |
| 2 Concept | three concepts (hook, picture, line, end card), one recommended | one concept |
| 3 Script and shots | 2-4 shots with times, camera, sound, text; a storyboard-studio board for bigger ads | the shot list |
| 4 Keyframes | one still per shot from your product photo (Nano Banana 3 or GPT Image 2.5) | the look |
| 5 Video draft | the model's own skill writes the prompt, the runner shows the price; 480p first | the price, then the draft |
| 6 Edit and check | `studio.py finish` (join, crop, text in the safe zone, end card, -14 LUFS), `studio.py check`, then the watch-through with ai-video-analyzer | the cut |
| 7 Final | only the approved shots at 720p/1080p, the same edit, checked again; other aspect ratios and a caption on request | done |

## Our test ad

An invented product ("ZESTLO" blood orange sparkling water, not a real brand), Reels 9:16, 11 s: one 9 s Seedance 2.5
480p draft on Pika from a Nano Banana 3 keyframe, three hook lines and an end card. Measured checklist: PASS. The
watch-through moved two text boxes and added the product to the end card before the cut was shown. Spend: $0.93 video,
$0.12 pictures, $0.11 checks. The inputs are in `examples/zestlo/`.

## What's inside

- `SKILL.md`: the seven stops Claude follows.
- `scripts/studio.py`: `doctor`, `plan`, `finish`, `check`, `kie`, `gate`, `log`.
- `references/`: the creative director's playbook (questions, formats, hooks), platform specs and safe zones, the checklist, who does what, providers and prices, `brief.json` and `edit.json`, the titles check.
- `examples/zestlo/`: the test ad's brief, concepts, shots, prompt and edit.

---

Made by Guy Aga for **Sparta by Guyaga**, the Hebrew-first AI club at https://guyaga.club. Members get the step-by-step video for this skill, the courses, hourly AI news and the community.
