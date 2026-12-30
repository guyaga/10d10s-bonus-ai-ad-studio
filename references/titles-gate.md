# Designed titles: shoot for the style, then gate the plate

Use this only when the member wants a designed title style from **ai-video-titles** (stomp titles that ride the subject,
HUD, callouts, text behind the subject). Plain hook lines and an end card don't need it.

1. Pick the style with the member from the ai-video-titles catalog (that skill owns the catalog conversation).
2. Read its plate contract (`ai-video-titles/references/plates.json`): one take or cuts, where the empty space must be,
   what must stay trackable. Put its `seedance_lines` into the shot prompt.
3. Generate the draft as usual.
4. `python scripts/studio.py gate RUN --style <STYLE-ID> --clip clips/shot1.mp4`, with `RUN/objects.json` listing what to track.
   - **Cuts:** motion continuity (about 300 corners tracked frame to frame) finds soft same-room cuts that ffmpeg's scene score misses.
   - **Tracking:** each object tracked in at least the style's minimum share of frames.
   - **Title space:** median free margin beside the main object on the style's side.
   - **Clean frame:** Gemini Helium watches the plate for text, logos, wrong subject, framing.
   Exit 3 = FAIL: add the `fix_for_prompt` line, regenerate. Never start titles on a FAIL.
5. Hand the passed plate and `track.json` to ai-video-titles.

Why it exists: every failure we had making titled AI ads happened at generation (a hidden cut at 10 s, no room for the
title, a cropped subject), and post can't fix any of them.
