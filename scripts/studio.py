"""ai-ad-studio: one short social video ad for a product, made the way an ad agency makes it.

    python studio.py doctor                         # what is installed and connected, and the next step
    python studio.py plan   RUN                     # brief.json -> plan.json: platform spec, model, length, price
    python studio.py kie    RUN --shot NAME ...     # Seedance 2.5 on kie.ai, for members whose only key is kie
    python studio.py finish RUN                     # edit.json -> draft cut: clips, on-screen text, end card, loudness
    python studio.py check  RUN [--video FILE]      # the pro checklist on the cut (measured part)
    python studio.py gate   RUN [--clip plate.mp4]  # titles plate check, for ads that get ai-video-titles styles
    python studio.py log    RUN "note"

RUN is a folder: brief.json (you write it from the opening questions) -> plan.json -> concept.md, shots.md ->
keyframes/ -> clips/ -> edit.json -> final.mp4 -> checklist.json. studio.json logs every step, price and verdict.

This script owns the decisions and the checks. Craft goes to the skill that owns it (see references/handoffs.md):
pictures nano-banano-pro / gpt2-image, video the seedance / kling / happy-wan runner (video.mjs), voice
ai-voice-audio, captions ultimate-subs-maker, designed titles ai-video-titles, the watch-through ai-video-analyzer.
"""
import argparse
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent.parent
SKILLS = Path(os.environ.get("CLAUDE_SKILLS_DIR", Path.home() / ".claude" / "skills"))
PLATFORMS = json.loads((HERE / "references" / "platforms.json").read_text(encoding="utf-8"))
TITLES = SKILLS / "ai-video-titles"
PLATES = TITLES / "references" / "plates.json"
KIE_PRICE = {"480p": 0.14, "720p": 0.315, "1080p": 0.57}   # Seedance 2.5 on kie.ai, USD per second (Dec 2026)


# ───────────────────────── small helpers ─────────────────────────
def load_env():
    """Read KEY=VALUE lines from the skill's .env (never printed). Real environment variables win."""
    f = HERE / ".env"
    if f.is_file():
        for line in f.read_text(encoding="utf-8").splitlines():
            m = re.match(r"\s*([A-Z0-9_]+)\s*=\s*(.*)\s*$", line)
            if m and not os.environ.get(m.group(1)):
                os.environ[m.group(1)] = m.group(2).strip().strip('"').strip("'")
    if not os.environ.get("ELEVENLABS_API_KEY") and os.environ.get("ELEVEN_API_KEY"):
        os.environ["ELEVENLABS_API_KEY"] = os.environ["ELEVEN_API_KEY"]


def load(p, default=None):
    p = Path(p)
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else default


def save(p, obj):
    Path(p).write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def log(run, step, **kw):
    s = load(run / "studio.json", {"steps": []})
    s["steps"].append({"t": time.strftime("%Y-%m-%d %H:%M"), "step": step, **kw})
    save(run / "studio.json", s)


def have(cmd):
    return shutil.which(cmd) is not None


def sh(args, cwd=None, timeout=600):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)


def ffprobe(path):
    r = sh(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)])
    if r.returncode:
        sys.exit(f"ffprobe could not read {path}: {r.stderr.strip()[:200]}")
    return json.loads(r.stdout)


# ───────────────────────── where the partner skills are ─────────────────────────
PARTNERS = [  # (folder names to look for, role in an ad, repo)
    (["brand-kit"], "brand colours, fonts, logo (brand.json)", "guyaga/brand-kit"),
    (["storyboard-studio"], "storyboard board for 3+ shot ads, with comments", "guyaga/10d10s-bonus-storyboard-studio"),
    (["nano-banano-pro"], "keyframes and product shots (Nano Banana 3)", "guyaga/10d10s-day01-image-generation"),
    (["gpt2-image"], "keyframes (GPT Image 2.5), the second image route", "guyaga/10d10s-bonus-gpt2-image"),
    (["seedance", "seedance-2-prompt-engineer"], "Seedance 2.6 / 2.5 prompts and runs", "guyaga/seedance"),
    (["kling"], "Kling 4.5 prompts and runs (first + last frame)", "guyaga/kling"),
    (["happy-wan"], "Happy Wan prompts and runs (talking, lip-sync)", "guyaga/happy-wan"),
    (["fal-ai-video-generation"], "the video pack: all three models in one runner", "guyaga/10d10s-day04-video-generation"),
    (["ai-voice-audio"], "voice-over, music, sound effects (ElevenLabs)", "guyaga/10d10s-day05-voice-audio"),
    (["ultimate-subs-maker"], "word-timed captions for speech", "guyaga/10d10s-bonus-ultimate-subs-maker"),
    (["ai-video-titles"], "designed motion titles, callouts, HUD", "guyaga/10d10s-bonus-ai-video-titles"),
    (["edit-director"], "edit doctrine and cut critique", "guyaga/edit-director"),
    (["ai-video-analyzer"], "the watch-through check before you show a cut", "guyaga/10d10s-day02-video-analyzer"),
    (["social-media-publisher"], "posting the finished ad", "guyaga/10d10s-day07-social-media"),
]
MODEL_SKILL = {"seedance-2.6": ["seedance", "fal-ai-video-generation"], "seedance-2.6-flash": ["seedance", "fal-ai-video-generation"],
               "seedance-2.5": ["seedance", "fal-ai-video-generation"], "kling-4.5": ["kling", "fal-ai-video-generation"],
               "happy-wan": ["happy-wan", "fal-ai-video-generation"]}


def skill_dir(names):
    for n in names:
        d = SKILLS / n
        if (d / "SKILL.md").is_file():
            return d
    return None


def runner_for(model):
    for n in MODEL_SKILL.get(model, []):
        d = SKILLS / n
        if (d / "video.mjs").is_file():
            return d / "video.mjs"
    return None


def providers():
    """Which video providers this member can use. CLI first, API key as the fallback."""
    out = {}
    out["fal"] = "genmedia CLI" if have("genmedia") else ("FAL_KEY" if os.environ.get("FAL_KEY") else None)
    out["pika"] = "PIKA_API_KEY" if os.environ.get("PIKA_API_KEY") else None
    hf = None
    if have("higgsfield"):
        try:
            r = sh([shutil.which("higgsfield"), "account", "status"], timeout=40)
            if r.returncode == 0:
                hf = "higgsfield CLI (signed in)"
            else:
                why = (r.stderr or r.stdout).strip().splitlines()
                hf = "higgsfield CLI installed, not ready: " + (why[0][:70] if why else "run higgsfield auth login")
        except Exception:
            hf = "higgsfield CLI (not checked)"
    if not hf and os.environ.get("HF_API_KEY") and os.environ.get("HF_API_SECRET"):
        hf = "HF_API_KEY + HF_API_SECRET"
    out["higgsfield"] = hf
    out["kie"] = "KIE_API_KEY" if (os.environ.get("KIE_API_KEY") or os.environ.get("KIE_AI_API_KEY")) else None
    return out


def active_brand():
    root = Path.home() / ".claude" / "brand-kits"
    act = root / "active.txt"
    if act.is_file():
        name = act.read_text(encoding="utf-8").strip()
        if (root / name / "brand.json").is_file():
            return root / name / "brand.json"
    return None


# ───────────────────────── doctor ─────────────────────────
def cmd_doctor(a):
    load_env()
    print("AI Ad Studio check\n")
    tools = {"python": sys.version.split()[0], "ffmpeg": have("ffmpeg") and have("ffprobe"), "node": have("node")}
    print(f"  python {tools['python']}   ffmpeg {'yes' if tools['ffmpeg'] else 'MISSING'}   node {'yes' if tools['node'] else 'MISSING'}")
    pv = providers()
    print("\nVideo providers (you need one; the runner uses yours, or the cheapest you have):")
    for k, v in pv.items():
        print(f"  {k:11} {v or 'not connected'}")
    print("\nPicture and check keys:")
    for k, why in (("GEMINI_API_KEY", "Nano Banana 3 keyframes, the watch-through check"), ("OPENAI_API_KEY", "GPT Image 2.5 keyframes (optional)"),
                   ("ELEVENLABS_API_KEY", "voice-over and music through ai-voice-audio (optional)")):
        print(f"  {k:19} {'set' if os.environ.get(k) else '-'}   {why}")
    if have("codex"):
        print("  codex CLI          yes   (ChatGPT plan: keyframes can also go through Codex image generation)")
    print("\nPartner skills (the studio hands each craft step to one of these):")
    missing = []
    for names, role, repo in PARTNERS:
        d = skill_dir(names)
        print(f"  {'yes' if d else ' - '}  {names[0]:24} {role}")
        if not d:
            missing.append((names[0], repo))
    b = active_brand()
    print(f"\nBrand kit: {b.parent.name if b else 'none yet (the studio asks for colours and a logo, or use brand-kit)'}")

    steps = []
    if not tools["ffmpeg"]:
        steps.append("Install ffmpeg (Windows: winget install Gyan.FFmpeg; Mac: brew install ffmpeg).")
    if not tools["node"]:
        steps.append("Install Node 18 or newer from https://nodejs.org (the video runner needs it).")
    if not any(pv.values()):
        steps.append("Connect one video provider. Easiest: Higgsfield - npm i -g @higgsfield/cli, then higgsfield auth login. "
                     "Or fal - irm https://genmedia.sh/install.ps1 | iex (Mac/Linux: curl -fsSL https://genmedia.sh/install | sh), then genmedia setup. "
                     "Or put PIKA_API_KEY (cheapest for Seedance, https://dev.pika.art/keys) in the skill's .env.")
    if not runner_for("seedance-2.6") and not runner_for("kling-4.5") and not runner_for("happy-wan"):
        if pv.get("kie"):
            steps.append("No video skill installed: you can still draft with Seedance 2.5 on your kie key (studio.py kie). "
                         "Better: install the seedance skill (git clone https://github.com/guyaga/seedance ~/.claude/skills/seedance).")
        else:
            steps.append("Install one video skill: git clone https://github.com/guyaga/seedance ~/.claude/skills/seedance")
    if not os.environ.get("GEMINI_API_KEY") and not os.environ.get("OPENAI_API_KEY"):
        steps.append("Add GEMINI_API_KEY (free at https://aistudio.google.com/apikey) for keyframes and the final check.")
    if not skill_dir(["ai-video-analyzer"]):
        steps.append("Recommended: install ai-video-analyzer for the watch-through check "
                     "(git clone https://github.com/guyaga/10d10s-day02-video-analyzer ~/.claude/skills/ai-video-analyzer).")
    print("\nNext step:" if steps else "\nReady. Say: \"Make me a short ad for <product>\".")
    for i, s in enumerate(steps, 1):
        print(f"  {i}. {s}")
    opt = [m for m in missing if m[0] not in ("ai-video-analyzer", "seedance")]
    if opt:
        print("\nOptional skills not installed (the studio works without them, with simpler fallbacks):")
        print("  " + ", ".join(f"{n} (github.com/{r})" for n, r in opt))
    sys.exit(1 if (not tools["ffmpeg"] or not any(pv.values())) else 0)


# ───────────────────────── plan ─────────────────────────
NEEDED = {  # field: the creative director's question
    "product": "What exactly are we selling? One line, plus a photo if you have one.",
    "audience": "Who is it for? Age, situation, and the one problem they have.",
    "offer": "What is the offer or reason to act now? (price, discount, free trial, launch, or 'none')",
    "platform": "Where will it run? reels, tiktok, shorts, stories, feed, youtube or linkedin",
    "goal": "What should the viewer do? (buy, sign up, visit, follow, remember the brand)",
    "cta": "The call to action, word for word (e.g. 'Order now - link in bio')",
    "language": "Language of the on-screen text and voice (he, en, ...)",
}
FORMATS = {  # format: (default model, why, shots)
    "product-hero": ("seedance-2.6", "Seedance holds product shape, light and camera moves best", 3),
    "ugc": ("happy-wan", "Happy Wan does a person talking to camera with lip-sync, Hebrew included", 2),
    "testimonial": ("happy-wan", "a real-feeling face speaking is the format; Happy Wan lip-syncs it", 2),
    "before-after": ("kling-4.5", "Kling 4.5 takes a first AND last frame, so the 'after' lands exactly", 2),
    "offer": ("seedance-2.6", "short punchy product shots under big offer text", 3),
    "app-demo": ("seedance-2.6", "a phone in a hand with the screen added in post (AI can't draw your real UI)", 3),
}
DRAFT = {"seedance-2.6": ("seedance-2.5", "480p"), "seedance-2.6-flash": ("seedance-2.6-flash", "720p"),
         "kling-4.5": ("kling-4.5", "480p"), "happy-wan": ("happy-wan", "480p"), "seedance-2.5": ("seedance-2.5", "480p")}


def cmd_plan(a):
    load_env()
    run = Path(a.run)
    brief = load(run / "brief.json") or sys.exit(f"Write {run / 'brief.json'} first: ask the opening questions in SKILL.md.")
    miss = {k: q for k, q in NEEDED.items() if not str(brief.get(k, "")).strip()}
    if miss:
        print("The brief is missing answers. Ask these (one message, short):")
        for k, q in miss.items():
            print(f"  - {k}: {q}")
        sys.exit(4)
    plat = brief["platform"].lower().split()[0].strip(",")
    if plat not in PLATFORMS or plat.startswith("_"):
        sys.exit(f"Unknown platform '{brief['platform']}'. Use one of: {', '.join(k for k in PLATFORMS if not k.startswith('_'))}")
    spec = PLATFORMS[plat]
    fmt = brief.get("format") or "product-hero"
    if fmt not in FORMATS:
        sys.exit(f"Unknown format '{fmt}'. Use one of: {', '.join(FORMATS)}")
    model, why_model, shots = FORMATS[fmt]
    model = brief.get("model") or model
    secs = int(a.seconds or brief.get("length_s") or spec["default_s"])
    lo, hi = spec["length_s"]
    secs = max(lo, min(hi, secs))
    end_card = float(brief.get("end_card_s", 1.5))
    gen_secs = max(4, int(secs - end_card + 0.5))
    draft_model, draft_res = DRAFT.get(model, (model, "480p"))
    brand = brief.get("brand_json") or (str(active_brand()) if active_brand() else None)
    plan = {
        "platform": plat, "spec": spec, "format": fmt, "length_s": secs, "generated_s": gen_secs, "end_card_s": end_card,
        "model": model, "draft": {"model": draft_model, "resolution": draft_res},
        "brand_json": brand, "provider": brief.get("provider", "auto"), "title_style": a.style or brief.get("title_style"),
        "decisions": [
            f"{spec['aspect']} at {spec['size'][0]}x{spec['size'][1]}: {spec['why']}",
            f"about {gen_secs + end_card:g} s total ({gen_secs} s generated + {end_card:g} s end card): short ads hold attention; the end card carries the CTA",
            f"{model}: {why_model}",
            f"draft first on {draft_model} {draft_res}: about a third of the final price; upgrade only the approved cut",
            f"{shots} shots: one idea per shot, the product on screen inside 2 s",
            "keep text out of the safe zones: " + ", ".join(f"{k} {int(v * 100)}%" for k, v in spec["safe"].items()),
        ],
        "approval_stops": ["brief", "concept", "script + shots", "keyframes", "video draft", "edit + checklist", "final render"],
    }
    rn = runner_for(draft_model)
    plan["runner"] = str(rn) if rn else None
    if rn and have("node"):
        cmd = ["node", str(rn), "price", "--model", draft_model, "--duration", str(gen_secs), "--resolution", draft_res, "--aspect", spec["aspect"]]
        if plan["provider"] != "auto":
            cmd += ["--provider", plan["provider"]]
        r = sh(cmd, timeout=90)
        plan["draft_price"] = (r.stdout or r.stderr).strip()
    elif draft_model == "seedance-2.5" and providers().get("kie"):
        plan["draft_price"] = f"kie.ai Seedance 2.5 {draft_res}: about ${KIE_PRICE[draft_res] * gen_secs:.2f}"
    else:
        plan["draft_price"] = "no runner installed for this model: run studio.py doctor"
    save(run / "plan.json", plan)
    log(run, "plan", platform=plat, format=fmt, model=model, seconds=secs)
    print(f"Plan for {brief['product']} on {spec['label']}:")
    for d in plan["decisions"]:
        print(f"  - {d}")
    print(f"\nDraft price ({gen_secs} s):\n{plan['draft_price']}")
    print(f"\nBrand: {brand or 'none: ask for 2 colours and a logo, or offer brand-kit'}")


# ───────────────────────── kie (Seedance 2.5 only) ─────────────────────────
KIE = "https://api.kie.ai/api/v1"


def kie_call(url, key, payload=None):
    req = urllib.request.Request(url, data=json.dumps(payload).encode() if payload is not None else None,
                                 method="POST" if payload is not None else "GET",
                                 headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json", "User-Agent": "ai-ad-studio"})
    return json.loads(urllib.request.urlopen(req, timeout=120).read())


def cmd_kie(a):
    """Seedance 2.5 on kie.ai: price first, --yes to submit, a shot name is never submitted twice."""
    load_env()
    key = os.environ.get("KIE_API_KEY") or os.environ.get("KIE_AI_API_KEY") or sys.exit("No KIE_API_KEY. Run studio.py doctor.")
    run = Path(a.run)
    (run / "clips").mkdir(parents=True, exist_ok=True)
    jobs_f = run / "clips" / "kie_jobs.json"
    jobs = load(jobs_f, {})
    if a.shot in jobs and jobs[a.shot].get("task"):
        j = jobs[a.shot]
        print(f"'{a.shot}' was already submitted ({j['task']}). Collecting it, not resubmitting.")
    else:
        usd = KIE_PRICE[a.resolution] * a.duration
        try:
            bal = float(kie_call(f"{KIE}/chat/credit", key)["data"])
        except Exception:
            bal = None
        print(f"Seedance 2.5 on kie.ai, {a.duration} s at {a.resolution}: about ${usd:.2f}. Balance: {bal if bal is not None else 'unknown'} credits.")
        if not a.yes:
            print("Nothing was sent. Ask the user; after a clear yes run the same command with --yes.")
            sys.exit(2)
        prompt = Path(a.prompt_file).read_text(encoding="utf-8") if a.prompt_file else a.prompt
        if not prompt:
            sys.exit("Give --prompt or --prompt-file.")
        inp = {"prompt": prompt, "resolution": a.resolution, "aspect_ratio": a.aspect, "duration": int(a.duration),
               "generate_audio": not a.no_audio}
        if a.start_url:
            inp["first_frame_url"], inp["aspect_ratio"] = a.start_url, "adaptive"
        r = kie_call(f"{KIE}/jobs/createTask", key, {"model": "bytedance/seedance-2-5", "input": inp})
        if r.get("code") != 200:
            sys.exit(f"kie refused the job: {r.get('msg') or r}")
        jobs[a.shot] = {"task": r["data"]["taskId"], "price_usd": round(usd, 2), "at": time.strftime("%Y-%m-%d %H:%M")}
        save(jobs_f, jobs)
        log(run, "kie-submit", shot=a.shot, usd=round(usd, 2))
    task = jobs[a.shot]["task"]
    for _ in range(240):
        d = kie_call(f"{KIE}/jobs/recordInfo?taskId={task}", key).get("data") or {}
        st = (d.get("state") or "").lower()
        if st in ("success", "succeeded", "completed"):
            rj = d.get("resultJson")
            urls = (json.loads(rj) if isinstance(rj, str) else (rj or {})).get("resultUrls") or []
            out = run / "clips" / f"{a.shot}.mp4"
            urllib.request.urlretrieve(urls[0], out)
            jobs[a.shot]["file"] = str(out)
            save(jobs_f, jobs)
            print(f"Saved {out}")
            return
        if st in ("fail", "failed", "error"):
            sys.exit(f"kie job failed: {d.get('failMsg') or d}")
        time.sleep(10)
    print(f"Still running. Run the same command again later to collect '{a.shot}' (it will not resubmit).")


def cmd_cost(a):
    """Kept for runs started with the first version: kie balance vs a Seedance 2.5 draft of this plan."""
    load_env()
    key = os.environ.get("KIE_API_KEY") or os.environ.get("KIE_AI_API_KEY")
    plan = load(Path(a.run) / "plan.json") or sys.exit("Run plan first.")
    if not key:
        sys.exit("No KIE_API_KEY. The video skills' runner shows live prices instead: see plan.json -> draft_price.")
    usd = KIE_PRICE["480p"] * plan["generated_s"] if "generated_s" in plan else None
    bal = float(kie_call(f"{KIE}/chat/credit", key)["data"])
    print(f"kie balance: {bal} credits (about ${bal / 200:.2f}). Seedance 2.5 480p draft of this plan: about ${usd:.2f}" if usd
          else f"kie balance: {bal} credits")


# ───────────────────────── finish (draft cut) ─────────────────────────
FONT_GUESS = ["C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/segoeuib.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
              "/Library/Fonts/Arial Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]


def find_font(brand, edit):
    for f in [edit.get("font_file"), (brand or {}).get("assets", {}).get("font_headline_file")] + FONT_GUESS:
        if f and Path(f).is_file():
            return Path(f)
    sys.exit("No font file found. Put \"font_file\": \"path/to/Font-Bold.ttf\" in edit.json.")


def hexcol(c, alpha=None):
    c = (c or "#000000").lstrip("#")
    return f"0x{c}" + (f"@{alpha}" if alpha is not None else "")


def cmd_finish(a):
    run = Path(a.run).resolve()
    plan = load(run / "plan.json") or sys.exit("Run plan first.")
    edit = load(run / "edit.json") or sys.exit(f"Write {run / 'edit.json'} first (see references/edit-json.md).")
    W, H = plan["spec"]["size"]
    safe = plan["spec"]["safe"]
    bj = Path(plan["brand_json"]) if plan.get("brand_json") else None
    if bj and not bj.is_absolute():
        bj = run / bj
    brand = load(bj) if bj else None
    bdir = bj.parent if bj else run
    col = (brand or {}).get("colors", {})
    prim, acc, txt = col.get("primary", "#111111"), col.get("accent", "#FF5A1F"), col.get("text", "#FFFFFF")
    work = run / "_finish"
    work.mkdir(exist_ok=True)
    shutil.copy(find_font(brand, edit), work / "font.ttf")

    # 1) clips -> one plate at the delivery size (scale to cover, centre crop)
    parts, inputs = [], []
    for i, c in enumerate(edit["clips"]):
        c = {"file": c} if isinstance(c, str) else c
        inputs += (["-ss", str(c["from"])] if "from" in c else []) + (["-to", str(c["to"])] if "to" in c else []) + ["-i", str(run / c["file"])]
        parts.append(f"[{i}:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,fps=30[v{i}];"
                     f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo[a{i}]")
    n = len(edit["clips"])
    fc = ";".join(parts) + ";" + "".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[pv][pa]"
    r = sh(["ffmpeg", "-y", *inputs, "-filter_complex", fc, "-map", "[pv]", "-map", "[pa]", "-c:v", "libx264", "-crf", "18",
            "-preset", "fast", "-c:a", "aac", str(work / "plate.mp4")], cwd=work)
    if r.returncode:
        sys.exit("ffmpeg could not join the clips (does every clip have sound? add keep_audio:false to mute):\n" + r.stderr[-800:])
    plate_s = float(ffprobe(work / "plate.mp4")["format"]["duration"])

    # 2) on-screen text inside the safe zone: one centred line per drawtext, read from files (no escaping trouble)
    sizes = {"xl": 0.085, "l": 0.065, "m": 0.048, "s": 0.036}
    top, bot = safe["top"], 1 - safe["bottom"]
    boxes, draws, nf = [], [], 0

    def lines_at(text, fs, y_px, color, boxcol, t0=None, t1=None):
        """Draw each line centred; returns the bottom y in pixels."""
        nonlocal nf
        for ln_ in text.split("\n"):
            f = f"l{nf}.txt"
            nf += 1
            (work / f).write_text(ln_, encoding="utf-8", newline="\n")
            bx = f"box=1:boxcolor={boxcol}:boxborderw={int(fs * 0.3)}" if boxcol else "box=0"
            en = f":enable='between(t,{t0},{t1})'" if t0 is not None else ""
            draws_ = f"drawtext=fontfile=font.ttf:textfile={f}:fontsize={fs}:fontcolor={color}:{bx}:x=(w-text_w)/2:y={int(y_px)}{en}"
            yield draws_
            y_px += fs * 1.45
        lines_at.bottom = y_px

    for t in edit.get("texts", []):
        fs = int(W * sizes.get(t.get("size", "l"), 0.065))
        n_l = t["text"].count("\n") + 1
        block = fs * 1.45 * n_l / H
        y0 = {"top": top + 0.015, "center": (top + bot - block) / 2, "lower": bot - block - 0.015}.get(t.get("pos", "top"), top + 0.015)
        boxcol = hexcol(t.get("box", prim), 0.78) if t.get("box", True) is not False else None
        draws += list(lines_at(t["text"], fs, y0 * H, hexcol(t.get("color", txt)), boxcol, t["from"], t["to"]))
        boxes.append({"text": t["text"], "from": t["from"], "to": t["to"], "y0": round(y0 - fs * 0.3 / H, 4),
                      "y1": round(y0 + block, 4)})
    vf = ",".join(draws) if draws else "null"
    r = sh(["ffmpeg", "-y", "-i", "plate.mp4", "-vf", vf, "-c:v", "libx264", "-crf", "18", "-preset", "fast", "-c:a", "copy", "texted.mp4"], cwd=work)
    if r.returncode:
        sys.exit("ffmpeg text pass failed:\n" + r.stderr[-800:])

    # 3) end card, laid out inside the safe band: logo, product image, headline, CTA button on the accent colour
    ec = edit.get("end_card")
    final_in = "texted.mp4"
    if ec:
        d = float(ec.get("seconds", plan.get("end_card_s", 1.5)))

        def asset(pth):
            if not pth:
                return None
            q = Path(pth)
            for base in (run, bdir):
                if not q.is_absolute() and (base / q).is_file():
                    return base / q
            return q if q.is_file() else None
        logo_p = asset(ec.get("logo") or (brand or {}).get("assets", {}).get("logo"))
        img_p = asset(ec.get("image"))
        band = bot - top
        hs, cs = int(W * 0.068), int(W * 0.055)
        slots, y = [], top + band * 0.04
        inputs = ["-f", "lavfi", "-t", str(d), "-i", f"color=c={hexcol(prim)}:s={W}x{H}:r=30",
                  "-f", "lavfi", "-t", str(d), "-i", "anullsrc=r=48000:cl=stereo"]
        over, k_in = [], 2
        if logo_p:
            shutil.copy(logo_p, work / ("logo" + logo_p.suffix))
            inputs += ["-i", "logo" + logo_p.suffix]
            lh = band * 0.12
            over.append(f"[{k_in}:v]scale=-1:{int(lh * H)}[i{k_in}]")
            slots.append((k_in, y))
            k_in += 1
            y += lh + band * 0.04
        if img_p:
            shutil.copy(img_p, work / ("img" + img_p.suffix))
            try:   # trim empty transparent margins so the product fills its slot
                from PIL import Image
                im = Image.open(work / ("img" + img_p.suffix))
                if im.mode == "RGBA" and im.getbbox():
                    im.crop(im.getchannel("A").getbbox()).save(work / ("img" + img_p.suffix))
            except Exception:
                pass
            inputs += ["-i", "img" + img_p.suffix]
            ih = band * (0.46 if logo_p else 0.55)
            over.append(f"[{k_in}:v]scale=-1:{int(ih * H)}[i{k_in}]")
            slots.append((k_in, y))
            k_in += 1
            y += ih + band * 0.04
        text_draws = list(lines_at(ec.get("headline", ""), hs, y * H, hexcol(txt), None)) if ec.get("headline") else []
        y = (lines_at.bottom / H + band * 0.03) if ec.get("headline") else y
        cta_y = min(y, bot - cs * 1.6 / H)
        text_draws += list(lines_at(ec.get("cta", ""), cs, cta_y * H, hexcol(prim), hexcol(acc)))
        fc = "[0:v]" + ",".join(text_draws) + "[t0]"
        last = "t0"
        if over:
            fc += ";" + ";".join(over)
            for n_, (k, yy) in enumerate(slots):
                fc += f";[{last}][i{k}]overlay=(W-w)/2:{int(yy * H)}[o{n_}]"
                last = f"o{n_}"
        fc += f";[{last}]format=yuv420p[ev]"
        r = sh(["ffmpeg", "-y", *inputs, "-filter_complex", fc, "-map", "[ev]", "-map", "1:a",
                "-c:v", "libx264", "-crf", "18", "-c:a", "aac", "endcard.mp4"], cwd=work)
        if r.returncode:
            sys.exit("ffmpeg end card failed:\n" + r.stderr[-800:])
        boxes.append({"text": (ec.get("headline", "") + "\n" + ec.get("cta", "")).strip(), "from": plate_s, "to": plate_s + d,
                      "y0": round(top + band * 0.04 - 0.005, 4), "y1": round(cta_y + cs * 1.45 / H, 4), "end_card": True})
        r = sh(["ffmpeg", "-y", "-i", "texted.mp4", "-i", "endcard.mp4", "-filter_complex",
                "[0:v]format=yuv420p,setsar=1[a];[1:v]format=yuv420p,setsar=1,fps=30[b];[a][0:a][b][1:a]concat=n=2:v=1:a=1[v][au]",
                "-map", "[v]", "-map", "[au]", "-c:v", "libx264", "-crf", "18", "-preset", "fast", "-c:a", "aac", "joined.mp4"], cwd=work)
        if r.returncode:
            sys.exit("ffmpeg join with end card failed:\n" + r.stderr[-800:])
        final_in = "joined.mp4"

    # 4) optional music bed under the clip sound, then loudness to -14 LUFS (social standard), measured in two passes
    out = run / (a.out or "final.mp4")
    total = float(ffprobe(work / final_in)["format"]["duration"])
    if edit.get("music"):
        mus = "music" + Path(edit["music"]).suffix
        shutil.copy(run / edit["music"], work / mus)
        r = sh(["ffmpeg", "-y", "-i", final_in, "-i", mus, "-filter_complex",
                f"[1:a]volume={edit.get('music_volume', 0.35)},afade=t=out:st={max(0, total - 1)}:d=1[m];[0:a][m]amix=inputs=2:duration=first:normalize=0[o]",
                "-map", "0:v", "-map", "[o]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "mixed.mp4"], cwd=work)
        if r.returncode:
            sys.exit("ffmpeg music mix failed:\n" + r.stderr[-800:])
        final_in = "mixed.mp4"
    fade = f"afade=t=out:st={max(0, total - 0.6)}:d=0.6"
    m = sh(["ffmpeg", "-hide_banner", "-i", final_in, "-af", fade + ",loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], cwd=work)
    js = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", m.stderr)
    ln = "loudnorm=I=-14:TP=-1.5:LRA=11"
    if js:
        mv = json.loads(js.group(0))
        if mv["input_i"] not in ("-inf", "inf"):
            ln += (f":measured_I={mv['input_i']}:measured_TP={mv['input_tp']}:measured_LRA={mv['input_lra']}"
                   f":measured_thresh={mv['input_thresh']}:offset={mv['target_offset']}:linear=true")
    r = sh(["ffmpeg", "-y", "-i", final_in, "-af", f"{fade},{ln}", "-ar", "48000", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
            "-movflags", "+faststart", str(out)], cwd=work)
    if r.returncode:
        sys.exit("ffmpeg audio pass failed:\n" + r.stderr[-800:])
    save(run / "finish.json", {"video": str(out), "size": [W, H], "plate_s": plate_s, "total_s": total, "text_boxes": boxes})
    log(run, "finish", video=out.name, seconds=round(total, 2))
    print(f"Draft cut: {out}  ({total:.1f} s, {W}x{H})")


# ───────────────────────── check (the pro checklist, measured part) ─────────────────────────
def lufs(path):
    r = sh(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"])
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    return float(m[-1]) if m else None


def motion_first(path, until=2.0):
    """Mean frame-to-frame change in the opening seconds vs the whole clip (0 = frozen)."""
    def mean_diff(extra):
        r = sh(["ffmpeg", "-hide_banner", *extra, "-i", str(path), "-vf", "scale=160:-2,tblend=all_mode=difference,signalstats,metadata=print:key=lavfi.signalstats.YAVG",
                "-f", "null", "-"])
        v = [float(x) for x in re.findall(r"YAVG=([\d.]+)", r.stderr)]
        return statistics.mean(v) if v else 0.0
    return mean_diff(["-t", str(until)]), mean_diff([])


def cmd_check(a):
    run = Path(a.run)
    plan = load(run / "plan.json") or sys.exit("Run plan first.")
    brief = load(run / "brief.json", {})
    fin = load(run / "finish.json", {})
    video = Path(a.video) if a.video else Path(fin.get("video") or run / "final.mp4")
    spec, safe = plan["spec"], plan["spec"]["safe"]
    p = ffprobe(video)
    v = next(s for s in p["streams"] if s["codec_type"] == "video")
    au = [s for s in p["streams"] if s["codec_type"] == "audio"]
    dur = float(p["format"]["duration"])
    w, h = int(v["width"]), int(v["height"])
    items = []

    def add(name, ok, detail, level="fail"):
        items.append({"check": name, "result": "pass" if ok else level, "detail": detail})

    tw, th = spec["size"]
    add("aspect ratio", abs(w / h - tw / th) < 0.01, f"{w}x{h}, needs {spec['aspect']} for {spec['label']}")
    add("delivery size", w >= tw and h >= th, f"{w}x{h} (final needs {tw}x{th}; a draft may be smaller)", "warn")
    lo, hi = spec["length_s"]
    add("length", lo <= dur <= hi, f"{dur:.1f} s, {spec['label']} range {lo}-{hi} s")
    add("sound track", bool(au), "has audio" if au else "silent: add music or sound (sound-on platforms punish silence)", "warn")
    L = lufs(video) if au else None
    if L is not None:
        add("loudness", -16 <= L <= -12, f"{L:.1f} LUFS (target -14)", "warn")
    first, whole = motion_first(video)
    add("motion in the first 2 s", first >= max(1.0, 0.5 * whole), f"opening change {first:.2f} vs average {whole:.2f} (a still open loses the scroll)", "warn")
    boxes = fin.get("text_boxes", [])
    hook = [b for b in boxes if b["from"] < 2.0 and not b.get("end_card")]
    add("hook text inside 2 s", bool(hook), hook[0]["text"].replace("\n", " ") if hook else "no on-screen hook line starts before 2 s")
    cta = [b for b in boxes if b["to"] >= dur - 3.0]
    add("CTA on screen at the end", bool(cta) and any(brief.get("cta", "").lower()[:12] in b["text"].lower() for b in cta),
        f"needs '{brief.get('cta', '')}' in the last 3 s")
    bad = [b["text"].replace("\n", " ")[:30] for b in boxes if b["y0"] < safe["top"] - 0.005 or b["y1"] > 1 - safe["bottom"] + 0.005]
    add("text inside the safe zone", not bad, "all text clear of the platform buttons" if not bad else f"outside: {bad}")
    long_t = [b["text"].replace("\n", " ")[:30] for b in boxes
              if len(b["text"].split()) / max(0.1, b["to"] - b["from"]) > (4.0 if b.get("end_card") else 3.2)]
    add("text readable in time", not long_t, "every line stays long enough (about 3 words a second over picture, 4 on the end card)" if not long_t else f"too fast: {long_t}", "warn")
    if brief.get("voiceover"):
        add("captions for speech", (run / "captions.srt").is_file() or bool(brief.get("captions_burned")),
            "voice-over needs captions (ultimate-subs-maker); most feeds play muted")
    fails = [i for i in items if i["result"] == "fail"]
    warns = [i for i in items if i["result"] == "warn"]
    verdict = "FAIL" if fails else ("PASS WITH WARNINGS" if warns else "PASS")
    watch = ["the product is clear and on screen in the first 2 s", "the hook line matches the picture",
             "no AI faults: melted hands, doubled objects, warped logo or label", "the brand name or logo is readable",
             "the CTA is readable and the end card holds long enough to act on"]
    res = {"video": str(video), "verdict": verdict, "measured": items, "watch_through": watch}
    save(run / "checklist.json", res)
    log(run, "check", verdict=verdict, fails=[i["check"] for i in fails], warns=[i["check"] for i in warns])
    for i in items:
        print(f"  {i['result'].upper():5} {i['check']:26} {i['detail']}")
    print(f"\nMeasured verdict: {verdict}")
    an = skill_dir(["ai-video-analyzer"])
    if an:
        print(f"Now the watch-through: python \"{an / 'analyze.py'}\" \"{video}\" --for ad   (then --for qa for AI faults)")
    else:
        print("Now watch it yourself (or install ai-video-analyzer) and confirm:")
    for wline in watch:
        print(f"  [ ] {wline}")
    sys.exit(3 if fails else 0)


# ───────────────────────── gate (titles plate check) ─────────────────────────
def count_cuts(clip):
    sys.path.insert(0, str(TITLES / "scripts"))
    from check_clip import count_cuts as _cc   # one detector, owned by ai-video-titles
    return _cc(clip)[0]


def gemini_check(clip, contract, brief):
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    f = client.files.upload(file=str(clip))
    while f.state.name == "PROCESSING":
        time.sleep(3)
        f = client.files.get(name=f.name)
    ask = f"""You are the plate checker for a motion-graphics pipeline. Titles will be added in post, so the plate must match
this contract exactly. Contract: {json.dumps(contract, ensure_ascii=False)}. Brief: {json.dumps(brief, ensure_ascii=False)}.
Return JSON only: {{"text_or_logos_visible": bool, "subject_ok": bool, "framing_ok": bool, "camera_ok": bool,
"products_visible_whole_take": bool, "single_unbroken_take": bool, "issues": [short strings with MM:SS], "fix_for_prompt": "one or two lines to add to the video prompt if it failed"}}"""
    r = client.models.generate_content(model=os.environ.get("AD_STUDIO_GEMINI_MODEL", "gemini-helium"), contents=[f, ask],
                                       config=types.GenerateContentConfig(response_mime_type="application/json"))
    try:
        client.files.delete(name=f.name)
    except Exception:
        pass
    return json.loads(r.text)


def cmd_gate(a):
    """For ads that get a designed title style from ai-video-titles: is this plate usable for that style?"""
    load_env()
    run = Path(a.run)
    if not PLATES.is_file():
        sys.exit("The titles check needs the ai-video-titles skill (its references/plates.json). Skip it for plain text ads.")
    plates = load(PLATES, {})
    plan = load(run / "plan.json") or sys.exit("Run plan first.")
    style = a.style or plan.get("title_style") or sys.exit("Give --style (an ai-video-titles style ID).")
    c = plates.get(style) or sys.exit(f"No plate contract for {style} in ai-video-titles.")
    g = c.get("gate", {})
    brief = load(run / "brief.json", {})
    clip = Path(a.clip) if a.clip else run / "plate.mp4"
    res = {"clip": str(clip), "style": style, "checks": {}, "fails": [], "warns": []}
    cuts = count_cuts(clip)
    res["checks"]["cuts"] = cuts
    planned = brief.get("cuts")
    if c.get("take") == "cut-list" and planned:
        missing = [p for p in planned if not any(abs(p - x) <= 0.6 for x in cuts)]
        extra = [x for x in cuts if not any(abs(p - x) <= 0.6 for p in planned)]
        res["checks"]["cut_plan"] = {"planned": planned, "missing": missing, "extra": extra}
        if missing:
            res["fails"].append(f"planned cuts missing at {missing}s")
        if len(extra) > g.get("max_extra_cuts", 1):
            res["fails"].append(f"unplanned cuts at {extra}s")
    elif len(cuts) > g.get("max_cuts", c.get("max_cuts", 0)):
        res["fails"].append(f"{len(cuts)} cut(s) at {cuts}s; the style allows {g.get('max_cuts', 0)}")
    objs, track = run / "objects.json", run / "track.json"
    if objs.is_file():
        if not track.is_file():
            subprocess.run([sys.executable, str(TITLES / "scripts" / "vtrack.py"), str(clip), str(objs), str(track), "--canvas", "1920x1080"], check=True)
        tr = load(track)
        W = tr["canvas"][0]
        cov = {k: round(sum(1 for b in v if b) / len(v), 3) for k, v in tr["objects"].items()}
        res["checks"]["track_coverage"] = cov
        for k, v in cov.items():
            if v < g.get("min_track_coverage", 0.8):
                res["fails"].append(f"'{k}' tracked in only {v:.0%} of frames")
        boxes = [b for b in tr["objects"][next(iter(tr["objects"]))] if b]
        if boxes:
            left = statistics.median(b[0] / W for b in boxes)
            right = statistics.median((W - b[2]) / W for b in boxes)
            side = c.get("negative_space", {}).get("side", "none")
            need = g.get("min_free_margin", c.get("negative_space", {}).get("min_frac", 0))
            have_m = {"left": left, "right": right, "both": min(left, right), "none": 1}.get(side, max(left, right))
            res["checks"]["free_margin"] = {"left": round(left, 3), "right": round(right, 3)}
            if have_m < need:
                res["fails"].append(f"title space {side}: median {have_m:.0%} free, needs {need:.0%}")
    if not a.no_gemini and os.environ.get("GEMINI_API_KEY"):
        gm = gemini_check(clip, c, brief)
        res["checks"]["gemini"] = gm
        if gm.get("text_or_logos_visible"):
            res["fails"].append("text or logos visible in the plate")
        if gm.get("subject_ok") is False:
            res["fails"].append("wrong or inconsistent subject")
        for k in ("framing_ok", "camera_ok", "products_visible_whole_take"):
            if gm.get(k) is False:
                res["warns"].append(f"{k} = false: {'; '.join(gm.get('issues', []))[:200]}")
        res["fix_for_prompt"] = gm.get("fix_for_prompt", "")
    res["verdict"] = "FAIL" if res["fails"] else ("PASS WITH WARNINGS" if res["warns"] else "PASS")
    save(run / "gate.json", res)
    log(run, "gate", verdict=res["verdict"], fails=res["fails"])
    print(json.dumps(res, ensure_ascii=False, indent=1))
    sys.exit(3 if res["fails"] else 0)


def cmd_log(a):
    log(Path(a.run), "note", text=a.text)


def main():
    ap = argparse.ArgumentParser(description="AI Ad Studio: one short social video ad, made like an agency makes it.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor", help="what is installed and connected").set_defaults(f=cmd_doctor)
    p = sub.add_parser("plan", help="brief.json -> plan.json"); p.add_argument("run")
    p.add_argument("--style", help="an ai-video-titles style ID, for the titles check"); p.add_argument("--seconds", type=float)
    p.add_argument("--res", help=argparse.SUPPRESS); p.set_defaults(f=cmd_plan)
    p = sub.add_parser("cost", help="kie.ai balance (older runs)"); p.add_argument("run"); p.set_defaults(f=cmd_cost)
    p = sub.add_parser("kie", help="Seedance 2.5 on kie.ai")
    p.add_argument("run"); p.add_argument("--shot", required=True); p.add_argument("--prompt"); p.add_argument("--prompt-file")
    p.add_argument("--duration", type=int, default=8); p.add_argument("--resolution", default="480p", choices=list(KIE_PRICE))
    p.add_argument("--aspect", default="9:16"); p.add_argument("--start-url", help="public URL of the first frame")
    p.add_argument("--no-audio", action="store_true"); p.add_argument("--yes", action="store_true"); p.set_defaults(f=cmd_kie)
    p = sub.add_parser("finish", help="edit.json -> draft cut"); p.add_argument("run"); p.add_argument("--out"); p.set_defaults(f=cmd_finish)
    p = sub.add_parser("check", help="the pro checklist"); p.add_argument("run"); p.add_argument("--video"); p.set_defaults(f=cmd_check)
    p = sub.add_parser("gate", help="titles plate check (needs ai-video-titles)"); p.add_argument("run"); p.add_argument("--clip")
    p.add_argument("--style"); p.add_argument("--no-gemini", action="store_true"); p.set_defaults(f=cmd_gate)
    p = sub.add_parser("log"); p.add_argument("run"); p.add_argument("text"); p.set_defaults(f=cmd_log)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
