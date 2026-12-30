# The pro checklist (before any cut is shown)

`studio.py check RUN` measures the first group. The second group needs eyes: run
`ai-video-analyzer` (`--for ad`, then `--for qa` for AI faults) and confirm each line yourself on its frame sheet.

## Measured by `studio.py check`
| Check | Pass when | Fix |
|---|---|---|
| Aspect ratio | matches the platform (9:16, 4:5, 16:9) | re-run `finish` with the right platform in the plan |
| Delivery size | final is 1080 wide (a 480p draft is a warning) | upgrade the approved cut |
| Length | inside the platform range | trim a shot, not the end card |
| Sound track | there is audio | keep the clip sound or add a music bed (ai-voice-audio) |
| Loudness | -16 to -12 LUFS (target -14) | `finish` normalises; check the music volume |
| Motion in the first 2 s | the opening moves at least half as much as the average | start on the action; cut the first half-second |
| Hook text inside 2 s | a text line starts before 2 s | move the hook line to 0.2-0.3 s |
| CTA at the end | the brief's CTA is on screen in the last 3 s | end card with the exact CTA |
| Safe zone | no text in the platform's top/bottom/side bands | `pos: top` or `center`; shorter lines |
| Readable in time | at most about 3 words a second | fewer words or longer on screen |
| Captions for speech | voice-over has captions | ultimate-subs-maker, burned in |

## Watched (analyzer frame sheets + your own look)
- The product is clear and on screen in the first 2 s.
- The hook line matches the picture.
- No AI faults: melted hands, doubled or merging objects, warped label or logo, flicker.
- The brand name or logo is readable.
- The CTA is readable and the end card holds long enough to act on.

Report to the member as a short table, pass/warn/fail with times, and what you will fix before they see the next version.
