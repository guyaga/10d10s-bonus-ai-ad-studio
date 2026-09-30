# AI Ad Studio: a Claude Code skill

**From an idea to a finished AI ad with motion titles, planned backwards from the titles.**

You pick a title style from the gallery. The style decides how the video must be shot: one take or cuts, where the
empty space for the titles goes, and what must stay trackable. The skill then:
1. writes the video prompt
2. checks your credits
3. generates the clip with Seedance 2.5
4. **checks the clip before any title work**: hidden cuts, tracking, room for titles, cropped subjects, text in frame
5. hands it to [ai-video-titles](https://github.com/guyaga/10d10s-bonus-ai-video-titles), which builds the titles
6. runs a final review

Style gallery (61 styles): **https://ai-video-titles-guyaga.netlify.app**

> מרעיון לפרסומת AI גמורה עם כותרות מושן. בוחרים סגנון כותרות מהגלריה, והסגנון קובע איך לצלם את הווידאו: טייק אחד או
> קאטים, איפה נשאר מקום לכותרות, ומה צריך להיות ניתן למעקב. הסקיל כותב את הפרומפט, בודק קרדיטים, מייצר ב-Seedance 2.5,
> בודק את הקליפ לפני שנוגעים בכותרות, ומעביר ל-ai-video-titles שבונה את הכותרות.

## Do I need this, or just ai-video-titles?

| You have… | Use |
|---|---|
| footage already (filmed, AI-generated, anything) | **ai-video-titles** alone: catalog → check your clip → build |
| an idea and want to shoot or prompt it yourself | **ai-video-titles** `check_clip.py plan` gives the shooting plan and the prompt lines |
| an idea and want it generated and titled end to end | **ai-ad-studio** (this skill), which calls ai-video-titles for the titles |

## Install

```
Install the ai-ad-studio skill from https://github.com/guyaga/10d10s-bonus-ai-ad-studio by cloning it to
~/.claude/skills/ai-ad-studio. It needs the ai-video-titles skill: if ~/.claude/skills/ai-video-titles is missing,
clone https://github.com/guyaga/10d10s-bonus-ai-video-titles there and run pip install -r requirements.txt and
python scripts/doctor.py in it. Then tell me which of GEMINI_API_KEY and KIE_API_KEY I have, and run
python ~/.claude/skills/ai-ad-studio/scripts/studio.py --help.
```
Keys:
- `KIE_API_KEY` (Seedance 2.5 on kie.ai): generation
- `GEMINI_API_KEY`: tracking and review

Also uses the `seedance-2-prompt-engineer` and `seedance-make-video` skills.

## The flow

```
brief.json → style from the gallery → studio.py plan  (the style's shooting requirements → prompt lines, cost)
          → prompt (seedance-2-prompt-engineer) → studio.py cost → generate (seedance-make-video --v 2.5)
          → studio.py gate  (FAIL = fix the prompt and regenerate; never title a broken clip)
          → ai-video-titles builds the titles → review → done
```
Every step, estimate and verdict is logged to `studio.json` in the run folder.

## What the clip check catches

It uses one detector, shared with ai-video-titles (`scripts/check_clip.py`), tested on real AI clips:
- a soft same-room cut at 10.0 s that ffmpeg's scene detection misses
- every planned hard cut in three multi-shot trailers, within ±0.6 s
- feet cropped at the frame edge
- a drone flying into an interior shot
- a clean 10 s one-take, which passed first try and went to a finished ad (NORTHLINE) in one run

Cost of the test ad: 630 kie credits (about $3) for the clip.
