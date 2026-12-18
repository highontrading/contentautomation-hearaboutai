"""Sound for Reels: keep the clip's own sound, otherwise add a track from brand/music/.

Every Reel must have sound. hap.post calls choose_audio() before rendering and
assert_has_sound() after rendering, and refuses to publish a silent Reel.
"""
import json
import random
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIBRARY = ROOT / "brand" / "music"
MANIFEST = LIBRARY / "manifest.json"

SILENT_DB = -45.0  # mean volume below this counts as no sound


def tracks():
    return json.loads(MANIFEST.read_text())["tracks"]


def mean_volume(path):
    """Mean volume in dB of the first audio stream, or None if there is no audio."""
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True)
    if not probe.stdout.strip():
        return None
    out = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-map", "0:a:0", "-af", "volumedetect", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    m = re.search(r"mean_volume:\s*(-?[\d.]+|-inf) dB", out)
    if not m or m.group(1) == "-inf":
        return None
    return float(m.group(1))


def has_sound(path):
    v = mean_volume(path)
    return v is not None and v > SILENT_DB


def credit(track):
    return f'Music: "{track["title"]}" by {track["artist"]} (incompetech.com), licensed under CC BY 4.0'


def recent_titles(captions):
    """Track titles named in recent captions, so the same song is not used back to back."""
    titles = set()
    for c in captions:
        for m in re.finditer(r'Music: "([^"]+)"', c or ""):
            titles.add(m.group(1))
    return titles


def pick(mood=None, avoid=(), seed=None):
    """A library track, matching the mood if given, avoiding recently used titles where possible."""
    all_tracks = tracks()
    pool = [t for t in all_tracks if not mood or mood.lower() in t["moods"]] or all_tracks
    fresh = [t for t in pool if t["title"] not in avoid] or [t for t in all_tracks if t["title"] not in avoid] or pool
    return random.Random(seed).choice(fresh)  # seeded, so a dry run and the real run pick the same track


def by_file(path):
    name = Path(path).name
    return next((t for t in tracks() if t["file"] == name), None)


def choose_audio(spec, spec_dir, recent_captions=()):
    """Decide the Reel's sound and update the spec in place.

    Returns (description, track or None). track is set when library music is used (it needs a caption credit).
    """
    resolve = lambda p: Path(p) if Path(p).is_absolute() else (spec_dir / p)
    media = spec.get("media") or {}

    if spec.get("music"):  # chosen by the run
        path = resolve(spec["music"])
        if not path.exists():
            raise SystemExit(f"Music file not found: {path}")
        spec["music"] = str(path.resolve())
        return f"music: {path.name}", by_file(path)

    if media.get("type") == "video" and media.get("src") and has_sound(resolve(media["src"])):
        media["audio"] = True  # keep the original sound
        return "original clip sound", None

    if media.get("type") == "video":
        media["audio"] = False
    track = pick(spec.get("music_mood"), recent_titles(recent_captions), seed=spec.get("headline"))
    spec["music"] = str((LIBRARY / track["file"]).resolve())
    return f'music: {track["title"]} (clip has no sound)', track


def add_credit(caption, track):
    """Put the music credit line in the caption, after the Source/Video lines."""
    line = credit(track)
    if line in caption:
        return caption
    lines = caption.split("\n")
    src = [i for i, l in enumerate(lines) if l.strip().startswith(("Video:", "Images:", "Source:"))]
    if src:
        lines.insert(src[-1] + 1, line)
        return "\n".join(lines)
    for i, l in enumerate(lines):
        if l.strip().startswith("Follow @hearaboutai"):
            lines.insert(i, line)
            return "\n".join(lines)
    for i in range(len(lines) - 1, -1, -1):  # otherwise before the hashtag line
        if lines[i].strip().startswith("#"):
            lines.insert(i, line)
            return "\n".join(lines)
    return caption + "\n" + line


def assert_has_sound(mp4):
    v = mean_volume(mp4)
    if v is None or v <= SILENT_DB:
        raise SystemExit(f"Rendered Reel is silent (mean volume {v} dB). Not publishing.")
    return v
