# The creative director's playbook

What a working ad maker asks, decides and refuses. SKILL.md points here at each stop.

## 1. The opening questions (one message, numbered, short)

Ask only what the member has not already said. Offer a default in brackets so "ok" is a full answer.

1. **Product.** What exactly are we selling, in one line? Do you have product photos? (Real photos beat generated ones: the label and shape stay true.)
2. **Audience.** Who is it for, and what is the one problem or wish they have right now?
3. **Offer.** Why act now? Price, discount, free trial, launch, limited stock, or none.
4. **Platform.** Where will it run? [Reels] (also: TikTok, Shorts, Stories, feed 4:5, YouTube 16:9, LinkedIn)
5. **Goal and CTA.** What should the viewer do, word for word? ["Shop now - link in bio"]
6. **Hook.** Anything you already know stops your audience? If not, I'll propose three.
7. **Brand.** I found brand kit `<name>`: use it? (No kit: two colours and a logo file are enough, or run brand-kit.)
8. **Language and voice.** Language of the text [the member's language]; voice-over or text only? [text only for a first ad]
9. **Length.** [the platform default, about 10 s]

Write the answers to `brief.json` (fields in SKILL.md) and repeat the brief back in five lines. **Stop 1: "Is this the brief?"**

## 2. Pick the format (one, not a mix)

| Format | When it wins | Default model | Why |
|---|---|---|---|
| `product-hero` | a product that looks good: drinks, cosmetics, gadgets, food | Seedance 2.6 | best at product shape, light, liquid and camera moves |
| `ugc` | trust products, apps, services; a person says it to camera | Happy Wan | talking heads with lip-sync, Hebrew included, up to 45 s |
| `testimonial` | a result someone can vouch for | Happy Wan | same as UGC, calmer, one quote |
| `before-after` | cleaning, beauty, home, fitness, editing apps | Kling 4.5 | first AND last frame: the "after" lands exactly as approved |
| `offer` | a sale or a launch date | Seedance 2.6 | quick product shots under big offer text |
| `app-demo` | software and apps | Seedance 2.6 + screen in post | AI can't draw your real UI: shoot a phone in a hand, paste the real screen later (ai-video-titles or a plain overlay) |

Say the choice and the one-line reason. The member can override any default.

## 3. Hooks that work in the first 2 seconds

Pick three that fit the brief, write each as picture + line:
- **The result first:** show the end state, then how. ("This took 4 minutes.")
- **The problem, exaggerated:** the pain in one visual gag.
- **Pattern break:** an impossible or unexpected motion on the product (splash, burst, slow-motion drop).
- **Direct callout:** "If you ___, stop scrolling."
- **The number:** a price, a time or a count on screen at frame 1.
- **The question:** one the viewer answers "yes" to in their head.
- **The sound cue:** a crisp product sound (can crack, click, pour) on frame 1 for sound-on platforms.

Rules: the product (or its effect) is on screen by 2 s. No logo intro. No slow fade-in. Motion starts on frame 1.

## 4. The concept (stop 2)

Offer **three concepts** in a table: name, hook, what we see, the line on screen, the end card. Mark one as recommended and say why in one line. Save the chosen one to `concept.md`.

## 5. Script and shots (stop 3)

A short ad is 2-4 shots. For each shot write: seconds, what we see, camera, sound, on-screen text, and what must stay true (label, colour, count).
- 6-10 s ad: hook shot (0-2 s), proof shot, product hero, end card (1.5 s).
- 15 s ad: hook, problem, solution, proof, end card.
- Text: 3-7 words per line, one line at a time, about 3 words a second at most.
- Voice-over: about 2.5 words a second. Leave the first half-second clean.
- 3 or more shots, or characters: hand the board to **storyboard-studio** so the member can comment per shot.

Save as `shots.md`. **Stop 3.**

## 6. Keyframes (stop 4)

One still per shot, at the delivery aspect, made with the member's product photo as a reference (nano-banano-pro `--ref product.jpg`, or gpt2-image). Check: label readable and correct, product shape true, room left for text in the safe zone. Show them side by side. **Stop 4.** Keyframes are cheap; fix here, not in video.

## 7. Video (stop 5)

Draft at 480p first (about a third of the price). Hand the prompt to the model's own skill: it knows the prompt order and the locks. Always pass the keyframe as the start image. Show the price and wait for a yes. One variable per retry. **Stop 5.**

## 8. Edit (stop 6)

Join the shots, put the hook line on by 0.3 s, keep text inside the safe zone, end on a brand card with the CTA for 1.5-2 s, loudness -14 LUFS. Then the checklist (`checklist.md`) and the watch-through. **Stop 6.**

## 9. Final (stop 7)

Only the approved cut is upgraded: regenerate at 720p/1080p (or `video.mjs finalize` for a 480p Kling or Seedance 2.5 draft), redo the finish with the same `edit.json`, check again. Offer other aspect ratios and the post caption last.

## Things a pro refuses (say why, offer the fix)
- A logo intro or a slow open: the scroll is gone by second 2.
- More than one message: pick the one that sells.
- Text over the platform buttons.
- Generated text on the product label: put the real label on through the keyframe reference, or cover it in post.
- A real person's face without their consent, or a competitor's brand.
- Claims the member can't prove ("best in the world", health promises).
