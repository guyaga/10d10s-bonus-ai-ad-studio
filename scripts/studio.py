"""ai-ad-studio: the thin conductor between the skills. It owns decisions and gates, never rendering or prompt craft.

    python studio.py plan   RUN_DIR --style STOMP-ESCORT --seconds 10 [--res 720p]
    python studio.py cost   RUN_DIR                      # kie balance vs this run's estimate (no spend)
    python studio.py gate   RUN_DIR [--clip plate.mp4]   # the plate gate: cuts, tracking, title space, clean frame
    python studio.py log    RUN_DIR "note"

RUN_DIR holds: brief.json (you write it) → plan.json (plan) → plate.mp4 (seedance-make-video) → gate.json (gate)
→ titles spec + render (ai-video-titles) → studio.json (running log of every step, cost and verdict).

Who does what (never duplicate these here):
  prompt text   seedance-2-prompt-engineer     generation    seedance-make-video (--v 2.5)
  tracking      ai-video-titles/scripts/vtrack.py
  titles        ai-video-titles (run_style.py / run_ad.py), final QA ai-video-titles/scripts/qa.py
"""
import argparse
import json
import os
import re
import statistics
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HOME = Path.home() / ".claude" / "skills"
TITLES = HOME / "ai-video-titles"
PLATES = TITLES / "references" / "plates.json"
PRICE = {"480p": 0.14, "720p": 0.315, "1080p": 0.57}      # kie Seedance 2.5, USD per second
CREDITS_PER_USD = 200                                        # kie: 63 credits/s at 720p = $0.315/s


def load(p, default=None):
    p = Path(p)
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else default


def save(p, obj):
    Path(p).write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def log(run, step, **kw):
    s = load(run / "studio.json", {"steps": []})
    s["steps"].append({"t": time.strftime("%Y-%m-%d %H:%M"), "step": step, **kw})
    save(run / "studio.json", s)


def contract_for(style):
    plates = load(PLATES, {})
    if style not in plates:
        sys.exit(f"No plate contract for {style} in {PLATES}. Add one there first (the titles skill owns style knowledge).")
    return plates[style]


def kie_balance():
    key = os.environ.get("KIE_API_KEY") or os.environ.get("KIE_AI_API_KEY")
    if not key:
        return None
    req = urllib.request.Request("https://api.kie.ai/api/v1/chat/credit", headers={"Authorization": f"Bearer {key}"})
    try:
        return float(json.loads(urllib.request.urlopen(req, timeout=30).read())["data"])
    except Exception:
        return None


# ───────────────────────── plan ─────────────────────────
def cmd_plan(a):
    run = Path(a.run)
    brief = load(run / "brief.json") or sys.exit(f"write {run / 'brief.json'} first (see SKILL.md → STEP 1)")
    c = contract_for(a.style)
    lo, hi = c.get("duration_s", [4, 30])
    sec = min(max(a.seconds, lo), hi, 30)
    usd = round(PRICE[a.res] * sec, 2)
    plan = {"style": a.style, "seconds": sec, "res": a.res, "aspect": c.get("aspect", "16:9"),
            "contract": c, "estimate": {"usd": usd, "credits": round(usd * CREDITS_PER_USD)},
            "prompt_must_include": c.get("seedance_lines", []),
            "track_objects": c.get("track", []), "brief": brief}
    save(run / "plan.json", plan)
    log(run, "plan", style=a.style, seconds=sec, est_usd=usd)
    print(json.dumps({k: plan[k] for k in ("style", "seconds", "res", "estimate", "prompt_must_include", "track_objects")},
                     ensure_ascii=False, indent=1))


# ───────────────────────── cost ─────────────────────────
def cmd_cost(a):
    run = Path(a.run)
    plan = load(run / "plan.json") or sys.exit("run plan first")
    bal, need = kie_balance(), plan["estimate"]["credits"]
    ok = bal is not None and bal >= need
    log(run, "cost", balance=bal, need=need, ok=ok)
    print(f"estimate: {need} credits (${plan['estimate']['usd']})  balance: {bal}  →  {'OK to generate' if ok else 'NOT ENOUGH / unknown'}")
    sys.exit(0 if ok else 2)


# ───────────────────────── gate ─────────────────────────
def count_cuts(clip):
    """Cuts by motion continuity, not colour. ffmpeg's scene score misses Seedance's soft same-room cuts (0.06 on a real
    cut vs 0.03 on a clean take). Instead: track ~300 corners frame to frame; a cut is a frame where most of them fail to
    carry over AND the luma histogram jumps. Calibrated on known plates: real cut = 75% lost + 0.13 hist; Seedance's
    internal segment seams on whole seconds reach ~46% lost but ~0.02 hist, so they don't count."""
    import cv2
    cap = cv2.VideoCapture(str(clip))
    fps, prev, n, cuts = cap.get(cv2.CAP_PROP_FPS) or 24, None, 0, []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        g = cv2.cvtColor(cv2.resize(fr, (320, 180)), cv2.COLOR_BGR2GRAY)
        if prev is not None:
            lost = 1.0
            p0 = cv2.goodFeaturesToTrack(prev, 300, 0.01, 6)
            if p0 is not None:
                _, st, err = cv2.calcOpticalFlowPyrLK(prev, g, p0, None, winSize=(21, 21), maxLevel=3)
                lost = 1 - ((st.ravel() == 1) & (err.ravel() < 12)).mean()
            hd = cv2.compareHist(cv2.calcHist([prev], [0], None, [32], [0, 256]), cv2.calcHist([g], [0], None, [32], [0, 256]),
                                 cv2.HISTCMP_BHATTACHARYYA)
            if (lost >= 0.65 and hd >= 0.08) or hd >= 0.25:
                cuts.append(round(n / fps, 2))
        prev, n = g, n + 1
    return cuts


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
"products_visible_whole_take": bool, "single_unbroken_take": bool, "issues": [short strings with MM:SS], "fix_for_prompt": "one or two lines to add to the Seedance prompt if it failed"}}"""
    r = client.models.generate_content(model="gemini-3.7-flash", contents=[f, ask],
                                       config=types.GenerateContentConfig(response_mime_type="application/json"))
    try:
        client.files.delete(name=f.name)
    except Exception:
        pass
    return json.loads(r.text)


def cmd_gate(a):
    run = Path(a.run)
    plan = load(run / "plan.json") or sys.exit("run plan first")
    c, g = plan["contract"], plan["contract"].get("gate", {})
    clip = Path(a.clip) if a.clip else run / "plate.mp4"
    res = {"clip": str(clip), "checks": {}, "fails": [], "warns": []}

    cuts = count_cuts(clip)
    res["checks"]["cuts"] = cuts
    planned = plan["brief"].get("cuts")
    if c.get("take") == "cut-list" and planned:
        # a cut-list plate must cut where the plan says (±0.6 s; Seedance often lands a few frames early)
        missing = [p for p in planned if not any(abs(p - x) <= 0.6 for x in cuts)]
        extra = [x for x in cuts if not any(abs(p - x) <= 0.6 for p in planned)]
        res["checks"]["cut_plan"] = {"planned": planned, "missing": missing, "extra": extra}
        if missing:
            res["fails"].append(f"planned cuts missing at {missing}s")
        if len(extra) > g.get("max_extra_cuts", 1):
            res["fails"].append(f"unplanned cuts at {extra}s")
    elif len(cuts) > g.get("max_cuts", c.get("max_cuts", 0)):
        res["fails"].append(f"{len(cuts)} cut(s) at {cuts}s; contract allows {g.get('max_cuts', 0)}")

    objs = run / "objects.json"
    track = run / "track.json"
    if objs.is_file():
        if not track.is_file():
            subprocess.run([sys.executable, str(TITLES / "scripts" / "vtrack.py"), str(clip), str(objs), str(track), "--canvas", "1920x1080"],
                           check=True)   # 1920x1080: the canvas the titles kit composes in
        tr = load(track)
        W = tr["canvas"][0]
        cov = {k: round(sum(1 for b in v if b) / len(v), 3) for k, v in tr["objects"].items()}
        res["checks"]["track_coverage"] = cov
        need = g.get("min_track_coverage", 0.8)
        for k, v in cov.items():
            if v < need:
                res["fails"].append(f"'{k}' tracked in only {v:.0%} of frames (needs {need:.0%})")
        main = next(iter(tr["objects"]))
        boxes = [b for b in tr["objects"][main] if b]
        if boxes:
            left = statistics.median(b[0] / W for b in boxes)
            right = statistics.median((W - b[2]) / W for b in boxes)
            res["checks"]["free_margin"] = {"left": round(left, 3), "right": round(right, 3), "object": main}
            side = c.get("negative_space", {}).get("side", "none")
            need_m = g.get("min_free_margin", c.get("negative_space", {}).get("min_frac", 0))
            have = {"left": left, "right": right, "both": min(left, right), "none": 1}.get(side, max(left, right))
            if have < need_m:
                res["fails"].append(f"title space {side}: median {have:.0%} free, needs {need_m:.0%}")
            # full-body styles: how often does the subject touch the top/bottom edge (feet or head cropped)?
            if "full body" in c.get("framing", ""):
                H = tr["canvas"][1]
                edge = sum(1 for b in boxes if b[1] <= H * .005 or b[3] >= H * .995) / len(boxes)
                res["checks"]["body_touches_edge"] = round(edge, 3)
                if edge > .40:          # calibrated: the shipped runway plate touches in 30% (last 9 s), warn only
                    res["fails"].append(f"subject cropped at the frame edge in {edge:.0%} of frames")
                elif edge > .05:
                    res["warns"].append(f"subject touches the frame edge in {edge:.0%} of frames (feet/head cropped)")
    else:
        res["checks"]["track_coverage"] = "skipped (no objects.json)"

    if not a.no_gemini:
        gm = gemini_check(clip, c, plan["brief"])
        res["checks"]["gemini"] = gm
        # Gemini is a second opinion: it can stop a run only for things it sees better than any measurement (text,
        # wrong subject). Framing/camera/visibility notes become warnings; the measured checks above decide those.
        if gm.get("text_or_logos_visible"):
            res["fails"].append("text or logos visible in the plate")
        if gm.get("subject_ok") is False:
            res["fails"].append("gemini: wrong or inconsistent subject")
        if c.get("take") == "one-take" and gm.get("single_unbroken_take") is False and not cuts:
            res["warns"].append("gemini sees a cut the motion check did not: scrub the plate before titles")
        for k in ("framing_ok", "camera_ok", "products_visible_whole_take"):
            if gm.get(k) is False:
                res["warns"].append(f"gemini: {k} = false: {'; '.join(gm.get('issues', []))[:200]}")
        res["fix_for_prompt"] = gm.get("fix_for_prompt", "")

    res["verdict"] = "FAIL" if res["fails"] else ("PASS WITH WARNINGS" if res["warns"] else "PASS")
    save(run / "gate.json", res)
    log(run, "gate", verdict=res["verdict"], fails=res["fails"], warns=res["warns"])
    print(json.dumps(res, ensure_ascii=False, indent=1))
    sys.exit(3 if res["fails"] else 0)


def cmd_log(a):
    log(Path(a.run), "note", text=a.text)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan"); p.add_argument("run"); p.add_argument("--style", required=True)
    p.add_argument("--seconds", type=float, default=10); p.add_argument("--res", default="720p", choices=list(PRICE))
    p.set_defaults(f=cmd_plan)
    p = sub.add_parser("cost"); p.add_argument("run"); p.set_defaults(f=cmd_cost)
    p = sub.add_parser("gate"); p.add_argument("run"); p.add_argument("--clip"); p.add_argument("--no-gemini", action="store_true")
    p.set_defaults(f=cmd_gate)
    p = sub.add_parser("log"); p.add_argument("run"); p.add_argument("text"); p.set_defaults(f=cmd_log)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
