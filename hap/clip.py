"""Download a short clip from an official YouTube video with yt-dlp.

  python3 -m hap.clip <youtube url> <start> <end> <out.mp4>      e.g. 00:12 00:38

- Uses yt-dlp with its JavaScript helper (yt-dlp[default]) and Node as the JS runtime.
- If YouTube answers "Too Many Requests" or "Sign in to confirm you're not a bot", it waits and tries
  again (3 tries in all). It does not try to get around the check.
- If the environment variable YT_COOKIES holds a YouTube cookies file (Netscape format, from a separate
  Google account made only for this; plain text or one line of base64), it is used to sign in. The cookies are written to a private temp
  file, deleted afterwards, and never printed.
Exit code 0 and the file exists on success; exit code 3 means YouTube blocked every try.
"""
import base64
import os
import subprocess
import sys
import tempfile
import time

BLOCKED = ("not a bot", "429", "Too Many Requests", "Sign in to confirm")


def download(url, start, end, out, tries=3, wait=75):
    cookie_file = None
    raw = os.environ.get("YT_COOKIES", "").strip()
    if raw:
        if "\t" not in raw:  # saved as one line of base64 (easier to paste into a settings field)
            try:
                raw = base64.b64decode(raw).decode()
            except ValueError:
                pass
        fd, cookie_file = tempfile.mkstemp(prefix="ytc_", suffix=".txt")
        with os.fdopen(fd, "w") as f:
            f.write(raw if raw.endswith("\n") else raw + "\n")
        os.chmod(cookie_file, 0o600)
    try:
        for i in range(tries):
            cmd = ["yt-dlp", "--js-runtimes", "node", "--no-playlist", "--retries", "3",
                   "-f", "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[ext=mp4]",
                   "--download-sections", f"*{start}-{end}", "--force-overwrites", "-o", out, url]
            if cookie_file:
                cmd[1:1] = ["--cookies", cookie_file]
            p = subprocess.run(cmd, capture_output=True, text=True)
            log = (p.stdout + p.stderr).replace(cookie_file or "\0", "<cookies>")
            if p.returncode == 0 and os.path.exists(out) and os.path.getsize(out) > 10000:
                print(f"ok: {out}")
                return 0
            errors = [l for l in log.splitlines() if "ERROR" in l or "WARNING" in l]
            print(f"try {i + 1}/{tries} failed: " + (errors[-1] if errors else log[-300:]), file=sys.stderr)
            if not any(b in log for b in BLOCKED):
                return 1  # a real error (video unavailable, bad time range): no point waiting
            if i < tries - 1:
                time.sleep(wait)
        print("YouTube blocked every try (bot check). Use a newsroom .mp4 or another allowed source.", file=sys.stderr)
        return 3
    finally:
        if cookie_file and os.path.exists(cookie_file):
            os.remove(cookie_file)


if __name__ == "__main__":
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    sys.exit(download(*sys.argv[1:]))
