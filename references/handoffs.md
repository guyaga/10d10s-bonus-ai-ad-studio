# Who does what

AI Ad Studio owns the brief, the creative decisions, the approval stops, the draft edit and the checklist.
Every craft step goes to the skill that owns it. `studio.py doctor` shows which ones are installed.

| Step | Hand to | Fallback when it is not installed |
|---|---|---|
| Brand colours, fonts, logo | **brand-kit** (`~/.claude/brand-kits/<name>/brand.json`) | ask for two colours and a logo file; write a small `brand.json` in the run folder |
| Edit doctrine for a longer or harder ad | **edit-director** (plan mode) | the playbook in `creative-director.md` |
| Board for 3+ shots or characters | **storyboard-studio** (`handoff.json`) | `shots.md` in the run folder |
| Keyframes, product shots | **nano-banano-pro** (Nano Banana 3, `--ref` your product photo) | **gpt2-image** (GPT Image 2.5). With a ChatGPT plan and Codex CLI, Codex image generation works too |
| Product / offer / app shots | **seedance** (Seedance 2.6, 2.5 for 480p drafts) | the video pack (**fal-ai-video-generation**), or `studio.py kie` for Seedance 2.5 on a kie key |
| Before/after with exact end frame | **kling** (Kling 4.5) | the video pack |
| UGC, testimonial, speech, Hebrew lip-sync | **happy-wan** | the video pack |
| Voice-over, music, sound effects | **ai-voice-audio** (ElevenLabs) | clip sound from the video model; no voice |
| Captions for speech | **ultimate-subs-maker** | plain lines in `edit.json` |
| Designed motion titles, callouts, HUD | **ai-video-titles** (then `studio.py gate` before titles) | plain text and end card from `studio.py finish` |
| Watch-through check | **ai-video-analyzer** (`--for ad`, `--for qa`) | watch it yourself against `checklist.md` |
| Posting and the caption | **social-media-publisher** | give the member the caption text |

All three video skills share one runner, `video.mjs` in their folder:
```
node ~/.claude/skills/seedance/video.mjs price --model seedance-2.5 --duration 8 --resolution 480p --aspect 9:16 --start keyframes/shot1.png
node ~/.claude/skills/seedance/video.mjs run   ... --prompt-file prompts/shot1.txt --name shot1 --out RUN/clips      (prints the price, stops)
node ~/.claude/skills/seedance/video.mjs run   ... --yes                                                              (after the member's yes)
node ~/.claude/skills/seedance/video.mjs status --out RUN/clips                                                       (collects; never resubmits)
```
`--provider auto` (default) uses the cheapest connected provider; pass `--provider fal|pika|higgsfield` to use the member's own.
