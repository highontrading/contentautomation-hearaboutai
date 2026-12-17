"""Render and publish one Hear About AI post.

  python3 -m hap.post <spec.json> --caption <caption.txt> [--dry-run] [--no-facebook]
  python3 -m hap.post --recent            # recent Instagram posts, for duplicate checks
  python3 -m hap.post --handles openai anthropicai google   # check @mentions exist

A spec with "slides" is a carousel; anything else is a Reel (see render/*.mjs).

Every Reel gets sound (hap/music.py): the clip's own sound when it has any, otherwise a track
from brand/music/ (pick a mood with "music_mood", or a file with "music"). The music credit is
added to the caption automatically, and a silent render is never published.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import music
from . import publish as pub

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out"

EMOJI = re.compile("[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF\u2190-\u21FF\u2B00-\u2BFF\uFE0F\u200D]")
DASHES = re.compile(r"[\u2010-\u2015\u2212]")  # hyphen variants, en/em dashes, minus


def check_caption(text):
    """House rules: detailed, no emojis, no dashes of any kind, Instagram limits."""
    problems = []
    if EMOJI.search(text):
        problems.append("contains emoji or symbols: " + "".join(sorted(set(EMOJI.findall(text)))))
    if DASHES.search(text):
        problems.append("contains en/em dashes")
    no_urls = re.sub(r"https?://\S+", "", text)
    if "-" in no_urls:
        problems.append("contains '-' (rephrase hyphenated words, e.g. 'high risk' not 'high-risk')")
    if len(text) > 2200:
        problems.append(f"too long ({len(text)} > 2200 characters)")
    words = len(re.findall(r"\b\w+\b", re.sub(r"[#@]\w+", "", text)))
    if words < 120:
        problems.append(f"too short ({words} words, aim for 150 to 300)")
    tags = re.findall(r"#\w+", text)
    if not 8 <= len(tags) <= 20:
        problems.append(f"{len(tags)} hashtags (use 8 to 20)")
    if len(re.findall(r"@[\w.]+", text)) > 15:
        problems.append("more than 15 @mentions")
    return problems


def enabled():
    cfg = json.loads((ROOT / "config" / "automation.json").read_text())
    return cfg.get("enabled", False)


def render(spec_path, kind, slug):
    OUT.mkdir(exist_ok=True)
    if kind == "reel":
        out = OUT / f"{slug}.mp4"
        subprocess.run(["node", str(ROOT / "render/render-reel.mjs"), str(spec_path), str(out)], check=True)
        return [out]
    d = OUT / slug
    subprocess.run(["node", str(ROOT / "render/render-carousel.mjs"), str(spec_path), str(d)], check=True)
    return sorted(d.glob("slide-*.jpg"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec", nargs="?")
    ap.add_argument("--caption")
    ap.add_argument("--dry-run", action="store_true", help="render and check, do not publish")
    ap.add_argument("--no-facebook", action="store_true")
    ap.add_argument("--recent", action="store_true")
    ap.add_argument("--handles", nargs="+")
    a = ap.parse_args()

    if a.recent:
        print(json.dumps(pub.recent_posts(), indent=1, ensure_ascii=False))
        return
    if a.handles:
        print(json.dumps(pub.valid_handles(a.handles), indent=1))
        return
    if not a.spec or not a.caption:
        ap.error("spec and --caption are required")

    spec_path = Path(a.spec).resolve()
    spec = json.loads(spec_path.read_text())
    caption = Path(a.caption).read_text().strip()
    kind = "carousel" if "slides" in spec else "reel"

    if not a.dry_run and not enabled():
        sys.exit("Automation is paused (config/automation.json has enabled: false). Nothing posted.")

    slug = spec_path.stem
    sound = None
    render_spec = spec_path
    if kind == "reel":
        try:
            recent = pub.recent_captions()
        except Exception:
            recent = []
        sound, track = music.choose_audio(spec, spec_path.parent, recent)
        if track:
            caption = music.add_credit(caption, track)
        render_spec = spec_path.with_name(slug + ".final.json")
        render_spec.write_text(json.dumps(spec, indent=1, ensure_ascii=False))

    problems = check_caption(caption)
    if problems:
        sys.exit("Caption rejected:\n  " + "\n  ".join(problems))

    files = render(render_spec, kind, slug)
    result = {"kind": kind, "files": [str(f) for f in files], "time": datetime.now(timezone.utc).isoformat()}
    if kind == "reel":
        result["sound"] = sound
        result["mean_volume_db"] = music.assert_has_sound(files[0])
        final_caption = spec_path.with_name(slug + ".final.caption.txt")
        final_caption.write_text(caption)
        result["caption_file"] = str(final_caption)
    if a.dry_run:
        print(json.dumps(result | {"dry_run": True}, indent=1))
        return

    if kind == "reel":
        result |= pub.ig_reel(str(files[0]), caption)
        if not a.no_facebook:
            try:
                result |= pub.fb_reel(str(files[0]), caption)
            except Exception as e:  # Instagram is the priority; report Facebook failures
                result["fb_error"] = str(e)
    else:
        result |= pub.ig_carousel([str(f) for f in files], caption)
        photo_ids = result.pop("_fb_photo_ids")
        if not a.no_facebook:
            try:
                result |= pub.fb_photos(photo_ids, caption)
            except Exception as e:
                result["fb_error"] = str(e)
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
