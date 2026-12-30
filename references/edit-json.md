# brief.json and edit.json

## brief.json (written after the opening questions)
```json
{
 "product": "ZESTLO blood orange sparkling water, zero sugar, 330 ml can",
 "product_photos": ["product.png"],
 "audience": "25-40 office workers who want a soda without sugar",
 "offer": "launch week: 6-pack for the price of 4",
 "platform": "reels",
 "goal": "buy",
 "cta": "Shop the 6-pack",
 "hook": "",
 "format": "product-hero",
 "language": "en",
 "voiceover": false,
 "length_s": 10,
 "provider": "auto",
 "brand_json": "brand/brand.json"
}
```
Required: `product, audience, offer, platform, goal, cta, language`. `studio.py plan` lists any missing answer as the
question to ask. Optional: `format` (product-hero, ugc, testimonial, before-after, offer, app-demo), `model`, `length_s`,
`provider` (auto, fal, pika, higgsfield), `brand_json` (defaults to the active brand kit), `voiceover`, `end_card_s`.

## edit.json (the draft cut)
```json
{
 "clips": [{"file": "clips/shot1.mp4", "from": 0, "to": 8}],
 "texts": [
  {"text": "Zero sugar.\nAll the zing.", "from": 0.2, "to": 2.6, "pos": "top", "size": "xl"},
  {"text": "Blood orange + real bubbles", "from": 3.0, "to": 5.8, "pos": "top", "size": "l"},
  {"text": "Launch week: 6 for the price of 4", "from": 6.0, "to": 8.0, "pos": "top", "size": "m"}
 ],
 "end_card": {"seconds": 1.6, "headline": "ZESTLO", "cta": "Shop the 6-pack", "logo": "brand/logo.png"},
 "music": null,
 "font_file": null
}
```
- `clips`: in order; `from`/`to` trim each one. Every clip needs a sound track (video models make one).
- `texts`: `pos` is `top`, `center` or `lower`, always placed inside the platform's safe zone. `size` is `xl`, `l`, `m`, `s`.
  `box: false` drops the backing box; `color` and `box` take `#RRGGBB`. A `\n` breaks the line.
- `end_card`: brand primary colour as the ground, headline in the text colour, the CTA on an accent button, the logo above.
- `music`: an audio file in the run folder (from ai-voice-audio); it sits under the clip sound and fades out.
- `font_file`: a .ttf for the text. Default: the brand kit's `assets.font_headline_file`, else a bold system font.
- **Hebrew or other right-to-left text:** plain ffmpeg text does not shape it reliably. Hand the text layer to
  ai-video-titles or ultimate-subs-maker, and use `finish` only for joining, end card and loudness.
