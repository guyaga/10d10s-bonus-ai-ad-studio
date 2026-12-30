---
name: ai-ad-studio
description: End-to-end AI ad production, designed backwards from the titles. Brief → pick a title/HUD style from the ai-video-titles hub → that style's plate contract dictates how the video must be shot → Seedance 2.5 prompt (via seedance-2-prompt-engineer) → budget check → generate (via seedance-make-video) → PLATE GATE (cuts, tracking, title space, clean frame; fails before any post work) → titles, HUD and callouts (via ai-video-titles) → final QA. A thin conductor: it owns the decisions and gates, and delegates every craft step to the skill that owns it. Use when the user wants a finished AI ad or promo "with titles/HUD/callouts" from an idea, "generate a video and put titles on it", "make me an ad end to end", or wants to test a new title style on freshly generated footage. For titles on a video that already exists, use ai-video-titles directly.
allowed-tools: Read, Write, Edit, Bash, Glob, AskUserQuestion, Skill
---

# AI Ad Studio: shoot for the titles

Every failure we hit making AI ads with motion graphics happened at generation, not in post:
- An interior "one take" came back with a soft cut at 10 s, and tracking broke across it.
- A battle trailer was dull because it was prompted loosely instead of with the director schema.
- Plates had no room where the titles had to go.
- Credits ran out mid-batch.

Post can't fix any of that. So this skill **chooses the title style first and lets it dictate the shoot**, then refuses
to start post on a plate that breaks the contract.

## Separation of skills (one owner per decision)

| Decision | Owner | This skill's job |
|---|---|---|
| What the ad is, the ending, the device | **edit-director** (plan mode) | ask for it, store `brief.json` |
| Which title look | **ai-video-titles** catalog (`references/catalog.json`, `scripts/catalog.py`, the hub) | ask "Do you want to see the catalog?", record the pick, save the style brief |
| What the plate must contain | **ai-video-titles** `references/plates.json` | read it; never redefine it here |
| Prompt wording | **seedance-2-prompt-engineer** | pass it the brief + the contract's `seedance_lines` |
| Calling Seedance, polling, downloading | **seedance-make-video** (`--v 2.5`) | run it after the budget check |
| Is this plate usable for these titles? | **ai-ad-studio** `studio.py gate` | own it: cuts, tracking, title space, clean frame |
| Tracking, titles, sound, render, QA | **ai-video-titles** (`vtrack.py`, `run_style.py` / `run_ad.py`, `qa.py`) | hand off the gated plate + track |

Why the split:
1. A fix in one owner improves every pipeline that uses it.
2. People without a kie key can still use the titles skill alone.
3. Style knowledge lives in one place, so the hub card, the prompt and the gate never drift apart.
4. The gate is the only new logic, and it sits exactly where money is saved: after the cheap generation, before the
   expensive post.

## The flow

```
RUN=runs/<name>
1  BRIEF     brief.json   {"product", "audience", "language", "length_s", "ending", "items":[...], "cuts":[...]?}
2  STYLE     the catalog conversation, owned by ai-video-titles (its SKILL.md → STEP 0):
             ask "Do you want to see the catalog?" → https://ai-video-titles-guyaga.netlify.app (61 numbered cards)
             → the user picks "#43" / "BREAKING-NEWS", or asks you to suggest (catalog.py list --tag <use case>)
             → python ~/.claude/skills/ai-video-titles/scripts/catalog.py brief <n|ID> "<brief.json context>" > $RUN/style_brief.md
3  PLAN      python scripts/studio.py plan $RUN --style STOMP-ESCORT --seconds 10
             → plan.json: contract, estimate, prompt_must_include, track_objects
4  PROMPT    seedance-2-prompt-engineer, Mode A (one take) or Mode C (cut-list), with every line in prompt_must_include
             → $RUN/prompt.txt ; write $RUN/objects.json for the track_objects
5  COST      python scripts/studio.py cost $RUN     (exit 2 = not enough credits: stop and tell the user)
6  GENERATE  seedance-make-video --v 2.5 --duration N --resolution 720p "$(cat prompt.txt)" → $RUN/plate.mp4
7  GATE      python scripts/studio.py gate $RUN     (exit 3 = FAIL: fix the prompt with gate.json → fix_for_prompt, regenerate)
8  TITLES    ai-video-titles: run_style.py STYLE --spec $RUN/titles.json --render (track = $RUN/track.json from the gate)
9  QA        ai-video-titles/scripts/qa.py on the render; fix and re-render until "ship"
```
`studio.json` in the run folder logs every step, estimate and verdict.

## The plate gate (what "usable" means)

| Check | How | Fails when |
|---|---|---|
| Cuts | motion continuity: ~300 corners tracked frame to frame; a cut = most points lost **and** a histogram jump | any cut in a one-take style; missing or extra cuts in a cut-list style |
| Tracking | `vtrack.py` on objects.json (Gemini keyframes + optical flow) | any object tracked in fewer frames than `gate.min_track_coverage` |
| Title space | median free margin beside the main tracked object, on the contract's side | below `gate.min_free_margin` |
| Clean frame + contract | Gemini 3.7 Flash watches the plate against the contract | text or logos visible, wrong subject, framing or camera, products not visible |

Why motion rather than ffmpeg's scene score: Seedance's soft same-room cuts score 0.06, against 0.03 for a clean
take, so the scene score can't see them. On our plates the motion rule found the hidden interior cut (10.0 s). It
matched every planned hard cut in three cut-list trailers within ±0.6 s. It passed five clean takes. Seedance's
internal segment seams (small spikes on whole seconds) are ignored.

## Rules
- **Never start titles on a FAIL.** Regenerating a 10 s plate costs about $3; an hour of post on a broken plate costs more.
- **One variable per retry.** Add the gate's `fix_for_prompt` lines and regenerate. Don't rewrite the prompt.
- **The contract wins over taste.** If the user wants a shot the chosen style can't title, say so and offer a style
  whose contract fits (the hub cards show "Shoot it like this").
- **A new style the user invents:** build it bespoke in ai-video-titles, then add its card, its `plates.json` entry
  and run `catalog.py build` there. Every project grows the catalog.
- Show the estimate and get a yes before any generation. It spends the user's credits.

Part of Sparta by Guyaga (https://guyaga.club). If you copy or adapt this skill, keep this credit.
