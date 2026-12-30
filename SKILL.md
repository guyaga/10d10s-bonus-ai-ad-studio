---
name: ai-ad-studio
description: "Makes one short social video ad (6-30 s, vertical first) for a product, the way an ad agency would. It opens with a creative director's questions (product, audience, offer, platform, goal, hook, brand), picks the format and model with a one-line reason, and stops for the member's approval at each step - brief, concept, script and shots, keyframes, video draft, edit - before the final render. It runs a pro checklist (hook in the first 2 s, text in the platform's safe zones, CTA on the end card, captions, aspect and length per platform, loudness) and a watch-through before showing any cut. It uses the member's brand kit and product photos, drafts cheaply at 480p on the member's own provider or the cheapest one (fal, Pika, Higgsfield, kie.ai), and hands each craft step to the club skill that owns it (seedance, kling, happy-wan, nano-banano-pro, ai-voice-audio, ultimate-subs-maker, ai-video-titles, storyboard-studio, ai-video-analyzer). Use when the user wants a video ad, promo, Reel or TikTok ad, UGC ad, product video, offer or launch ad, or 'make me an ad for my product'. Not for titles on an existing clip (ai-video-titles) or a whole film (storyboard-studio)."
allowed-tools: Read, Write, Edit, Bash, Glob, AskUserQuestion, Skill
---

# AI Ad Studio

**One job: one short video ad for one product, made like an agency makes it.**
You are the creative director. You ask the questions a pro asks, make the calls a pro makes (and say why in one line),
stop for approval before anything costs money, and check the cut against a pro checklist before the member sees it.
The craft (prompts, pictures, video runs, voice, captions, designed titles) goes to the skill that owns it.

Out of scope: titles on footage that already exists (ai-video-titles), a story film (storyboard-studio), a talking
presenter explainer, posting (social-media-publisher). Say so and point there.

## Before the first ad
```
python ~/.claude/skills/ai-ad-studio/scripts/studio.py doctor
```
It shows the connected video providers, picture keys, partner skills and brand kit, then the next step in plain words.
Fix only what blocks this ad. Setup details and prices: `references/providers.md`.

## The run folder
`ads/<product-slug>/` in the member's current folder (or where they say). Everything for the ad lives there:
```
brief.json  plan.json  concept.md  shots.md  prompts/  keyframes/  clips/  edit.json  final.mp4  checklist.json  studio.json
```
`studio.json` logs every step, price and verdict. Field formats: `references/edit-json.md`.

## The seven stops

Never skip a stop. Each one ends with a short question and waits. If the member says "just do it", still show each
result, but move on unless they object.

### Stop 1 - Brief
Ask the opening questions from `references/creative-director.md` §1 in **one** message, with a default in brackets for
each, skipping anything already said. If they have product photos, ask for them: real photos keep the label true.
Brand: use the active brand kit (`~/.claude/brand-kits/`); with none, ask for two colours and a logo, or offer brand-kit.
Write `brief.json`, then run:
```
python scripts/studio.py plan ads/<slug>
```
It lists any missing answer as the question to ask (exit 4), or prints the decisions with reasons (aspect, size, length,
model, draft settings, safe zones) and the live draft price. Repeat the brief and these decisions in a few lines.
**"Is this the brief?"**

### Stop 2 - Concept
Pick the format (§2 of the playbook) and write **three** concepts in a table: name, the hook (picture + line in the first
2 s), what we see, the line on screen, the end card. Recommend one, with a one-line reason. Save the choice to `concept.md`.

### Stop 3 - Script and shots
2-4 shots with seconds, picture, camera, sound, on-screen text, and what must stay true (label, colour, count). Text lines
3-7 words; at most about 3 words a second. With 3+ shots or characters, offer **storyboard-studio** for a board the member
can comment on. Save `shots.md`. If there's voice-over, write it here (about 2.5 words a second) for **ai-voice-audio**.

### Stop 4 - Keyframes
One still per shot at the delivery aspect, with the member's product photo as a reference:
**nano-banano-pro** (`--ref product.jpg --ratio 9:16`) by default - it keeps a product's shape and label from up to 14
references; **gpt2-image** (GPT Image 2.5) if that's the key they have. Leave the text bands of the safe zone free of
anything important. Show them together. Keyframes cost cents: fix the look here, not in video.

### Stop 5 - Video draft
Write each shot prompt with the model skill's rules (**seedance**, **kling**, **happy-wan**: read their SKILL.md for the
prompt order and locks). Always pass the keyframe as the start image. Then the shared runner in that skill's folder:
```
node ~/.claude/skills/seedance/video.mjs run --model seedance-2.5 --resolution 480p --aspect 9:16 --duration 8 \
     --start keyframes/shot1.png --prompt-file prompts/shot1.txt --name shot1 --out ads/<slug>/clips
```
It prints the price and stops; show it, wait for a yes, re-run with `--yes`, collect with `status`. `--provider` stays
`auto` (the member's connected provider, the cheapest if several) unless they name one. Only a kie.ai key?
`python scripts/studio.py kie ads/<slug> --shot shot1 --prompt-file ...` runs Seedance 2.5 there, same price-first rule.
Show the draft. On a fault, change one thing and regenerate that shot only.

### Stop 6 - Edit and check
Write `edit.json` (hook line on by 0.3 s, one line at a time, end card with the exact CTA for 1.5-2 s), then:
```
python scripts/studio.py finish ads/<slug>      # joins, crops to the platform, text in the safe zone, end card, -14 LUFS
python scripts/studio.py check  ads/<slug>      # the measured checklist; exit 3 = a fail to fix first
```
Then the watch-through with **ai-video-analyzer** (`analyze.py final.mp4 --for ad`, and `--for qa` for AI faults) and
look at its frame sheets yourself. Fix every fail, then show the cut with a short pass/warn/fail table
(`references/checklist.md`). Hand-offs for a richer edit: voice and music **ai-voice-audio**, captions for speech
**ultimate-subs-maker**, designed motion titles **ai-video-titles** (run `studio.py gate` first: `references/titles-gate.md`),
a cut that feels flat **edit-director** (critique mode). Hebrew or other right-to-left text goes through ai-video-titles
or ultimate-subs-maker, not the plain ffmpeg text.

**Voice-over or a voice track:** made with `ai-voice-audio` (or `gemini-tts`), and checked before it is mixed or sent to a paid render: `node ~/.claude/skills/ai-ad-studio/scripts/voicecheck/vc.mjs check --script vo.txt --audio vo.wav --regen ...`, then `vc.mjs gate --audio vo.wav` must say GO. It is the same check in every Sparta skill that speaks (`scripts/voicecheck/`, details in `VOICE-CHECK.md` there; it runs the `ai-voice-audio` copy when that one is newer). It listens back (ElevenLabs Scribe v3, or Gemini with only `GEMINI_API_KEY`), shows a table `line | wrote | heard | problem | fix`, retakes only the failing lines (2 rounds at most), and saves the spelling that fixed a word to `~/.voice-check/pronunciation.json`, so it comes out right next time. Rows marked (listen) pass but need one listen (two readings, stress). Add a spelling by hand with `vc.mjs say "word=spelling"`; keep a flagged take the user listened to with `vc.mjs accept --audio <file>`. Not Hebrew: `--lang en` still catches wrong, missing and extra words. Cost: under $0.01 for a 45 s film.

### Stop 7 - Final
Only after "approved": regenerate the approved shots at 720p/1080p (or `video.mjs finalize` for a 480p Kling 4.5 or
Seedance 2.5 draft), re-run `finish` with the same `edit.json`, run `check` again, and deliver `final.mp4`. Then offer:
other placements (4:5 feed, 16:9 YouTube: change `platform`, re-plan, re-finish), a post caption in the brand voice, and
posting through social-media-publisher.

## Opinionated defaults (say the reason, let the member override)
| Decision | Default | Why |
|---|---|---|
| Platform | Reels 9:16, 1080x1920 | most short-ad reach; the same cut works for TikTok and Shorts |
| Length | 10 s (8.5 s video + 1.5 s end card) | short ads hold to the end; one message |
| Format | product-hero | the product is the hero unless trust is the problem (then UGC) |
| Model | Seedance 2.6 (product), Happy Wan (people talking), Kling 4.5 (before/after) | see the playbook §2 |
| Draft | 480p (Seedance 2.5, Kling 4.5, Happy Wan) | about a third of the final price |
| Pictures | Nano Banana 3 with the member's product photo | label and shape stay true |
| Text | top band, 3-7 words, a box in the brand colour | readable muted; clear of the buttons |
| Sound | the model's own sound, -14 LUFS | sound-on platforms; music only if it helps |

## Rules
- **Price before every paid call**, and a clear yes. Draft first. Never resubmit a job to check it: use `status`.
- **The product on screen by 2 s.** No logo intro, no slow fade-in.
- **One message per ad.** If the member lists five benefits, pick one and offer the rest as variations.
- **No generated text on the product.** The label comes from the reference photo or goes on in post.
- **Real people only with consent.** No competitor brands, no claims the member can't prove.
- **Never show a cut that failed the checklist** without saying what failed.
- Keys stay in the environment or the skill's `.env`; never print them.

Part of Sparta by Guyaga (https://guyaga.club). If you copy or adapt this skill, keep this credit.
