"""Turn 1 to 4 official photos into a moving clip for a Reel (when there is no usable video).

  python3 -m hap.photoclip <out.mp4> --seconds 18 photo1.jpg photo2.jpg [photo3.jpg ...]

Each photo gets a slow zoom and pan (alternating in and out), with a soft crossfade between photos.
The clip is 1080x608 (the Reel's clip area) and silent, so hap.post adds library music to the Reel.
Use it as the spec's media: {"type": "video", "src": "clip.mp4"}.
"""
import argparse
import subprocess
import sys

W, H, FPS, FADE, ZOOM = 1080, 608, 30, 0.6, 0.10


def make(out, photos, seconds):
    n = len(photos)
    if not 1 <= n <= 4:
        sys.exit("Use 1 to 4 photos.")
    per = (seconds + FADE * (n - 1)) / n  # each photo's time on screen, fades overlap
    frames = round(per * FPS)
    args = ["ffmpeg", "-v", "error", "-y"]
    for p in photos:
        args += ["-loop", "1", "-framerate", str(FPS), "-t", f"{per:.3f}", "-i", p]
    chains = []
    for i in range(n):
        zin = i % 2 == 0
        z = f"1+{ZOOM}*on/{frames}" if zin else f"{1 + ZOOM}-{ZOOM}*on/{frames}"
        # drift sideways a little while zooming (left to right, then right to left)
        x = f"(iw-iw/zoom)*({'on' if i % 4 < 2 else f'{frames}-on'})/{frames}"
        chains.append(
            f"[{i}:v]scale={W * 2}:{H * 2}:force_original_aspect_ratio=increase,crop={W * 2}:{H * 2},"
            f"zoompan=z='{z}':x='{x}':y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={FPS},setsar=1,format=yuv420p[v{i}]")
    last = "v0"
    for i in range(1, n):
        offset = i * (per - FADE)
        chains.append(f"[{last}][v{i}]xfade=transition=fade:duration={FADE}:offset={offset:.3f}[x{i}]")
        last = f"x{i}"
    args += ["-filter_complex", ";".join(chains), "-map", f"[{last}]", "-t", str(seconds),
             "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS), out]
    subprocess.run(args, check=True)
    print(f"ok: {out} ({seconds}s, {n} photos)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("photos", nargs="+")
    ap.add_argument("--seconds", type=float, default=18)
    a = ap.parse_args()
    make(a.out, a.photos, a.seconds)
