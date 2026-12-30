# Shots (stop 3) - one 9 s Seedance generation in three beats + 1.5 s end card

| Shot | Seconds | Picture | Camera | Sound | Text on screen | Must stay true |
|---|---|---|---|---|---|---|
| 1 Hook | 0-3 | the can bursts up through crushed orange-tinted ice, droplets and ice chips in the air | low macro, slight push-in | ice crunch, can hiss | "Zero sugar.\nAll the zing." (0.2-2.8) | can shape, ZESTLO label from the keyframe |
| 2 Pour | 3-6 | sparkling drink pours into a tall glass with a blood-orange slice, bubbles rising | side close-up, locked | fizz, pour | "Blood orange.\nReal bubbles." (3.1-5.8) | one glass, one slice |
| 3 Hero | 6-9 | a hand lifts the can into warm sunlight against a cream wall, the can turns label to camera and holds still | medium close-up, slow orbit then still | fizz tail | "Launch week:\n6 for the price of 4" (6.1-8.9) | label to camera, still last second |
| End card | 9-10.5 | brand ground, logo, CTA button | - | - | ZESTLO / Shop the 6-pack | exact CTA |

## Keyframe prompts used (nano-banano-pro, 1K)
- `brand/product.png` (stand-in for the member's product photo, 3:4): "Studio packshot of a 330 ml slim aluminium drink can for an invented brand. The can is deep blood-orange with a cream band; the wordmark 'ZESTLO' in bold black condensed capitals runs vertically; below it the small line 'BLOOD ORANGE SPARKLING - ZERO SUGAR'. Condensation droplets on the can. Plain warm cream background, soft shadow, front view, sharp label."
- `keyframes/shot1.png` (9:16, `--ref brand/product.png`): "Vertical 9:16 ad keyframe. The can from image 1, exactly as it is (same colours, same vertical ZESTLO wordmark, same small text), bursting upward out of a bed of crushed ice, caught mid-motion: ice chips and droplets flying around it, frozen in the air. The can sits in the centre of the frame, label facing the camera and sharp. Low macro angle, warm backlight from behind giving orange rim light, deep dark brown-black background. The top quarter of the frame is calm dark background with nothing important in it. Photographic, high contrast, no extra text, no other logos."
- `brand/product-cutout.png` (`--ref brand/product.png --background transparent`): "The can from image 1, exactly as it is, isolated on a transparent background, no shadow."
