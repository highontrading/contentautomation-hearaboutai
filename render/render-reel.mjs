// Render a Hear About AI Reel from a JSON spec.
//   node render/render-reel.mjs <spec.json> <out.mp4>
// Spec: { layout?:"clip", headline, kicker?, beats:[{text, seconds}], duration?, media?:{type:"image"|"video", src, audio?:true}, music?, endCard? }
// media.audio:true keeps the clip's own sound (only if the clip has an audio stream). music: a track used instead.
// hap/post.py decides this (hap/music.py): a Reel is never published without sound.
// Text in *asterisks* is shown in the accent colour.
import { createRequire } from 'node:module';
import { spawn } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { resolve, dirname } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const { chromium } = createRequire(import.meta.url)('playwright'); // global install, found via NODE_PATH
const here = dirname(fileURLToPath(import.meta.url));
const [specPath, outPath] = process.argv.slice(2);
if (!specPath || !outPath) { console.error('usage: render-reel.mjs <spec.json> <out.mp4>'); process.exit(2); }
const spec = JSON.parse(readFileSync(specPath, 'utf8'));
const specDir = dirname(resolve(specPath));
const abs = p => (p.startsWith('/') ? p : resolve(specDir, p));
if (spec.media?.src) spec.media.src = spec.media.type === 'image' ? pathToFileURL(abs(spec.media.src)).href : abs(spec.media.src);
const FPS = 30;

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
await page.goto(pathToFileURL(resolve(here, 'reel.html')).href);
const { duration, panel } = await page.evaluate(s => window.setup(s), spec);
const frames = Math.ceil(duration * FPS);

// --stills=0.5,4,12 : write PNG previews next to <out> instead of a video
const stills = process.argv.find(a => a.startsWith('--stills='));
if (stills) {
  for (const t of stills.slice(9).split(',').map(Number)) {
    await page.evaluate(t => window.draw(t), t);
    await page.screenshot({ path: outPath.replace(/\.\w+$/, '') + `_t${t}.png` });
  }
  await browser.close();
  console.log(JSON.stringify({ stills: true, seconds: duration }));
  process.exit(0);
}

// ffmpeg: [base black] + [optional video in the panel] + [overlay frames with alpha] + [audio]
const args = ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-i', 'pipe:0'];
let filter, idx = 1;
const video = spec.media?.type === 'video';
if (video) { args.push('-stream_loop', '-1', '-i', spec.media.src); idx++; }
if (spec.music) { args.push('-stream_loop', '-1', '-i', abs(spec.music)); }
else { args.push('-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo'); }
const audioIn = idx;
if (video) {
  filter = `color=c=0x050608:s=1080x1920:r=${FPS}:d=${duration}[base];` +
    `[1:v]scale=${panel.w}:${panel.h}:force_original_aspect_ratio=increase,crop=${panel.w}:${panel.h},setsar=1,fps=${FPS}[vid];` +
    `[base][vid]overlay=${panel.x}:${panel.y}:shortest=1[b2];[b2][0:v]overlay=0:0:format=auto[v]`;
} else {
  filter = `color=c=0x050608:s=1080x1920:r=${FPS}:d=${duration}[base];[base][0:v]overlay=0:0:format=auto[v]`;
}
const clipAudio = video && spec.media.audio === true && !spec.music;  // keep the clip's own sound
const afilter = clipAudio ? `[1:a]aresample=44100,afade=t=out:st=${Math.max(0, duration - 0.8)}:d=0.8[a]` : spec.music ? `[${audioIn}:a]volume=0.8,afade=t=out:st=${Math.max(0, duration - 1.2)}:d=1.2[a]` : `[${audioIn}:a]anull[a]`;
args.push('-filter_complex', `${filter};${afilter}`, '-map', '[v]', '-map', '[a]', '-t', String(duration),
  '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p', '-profile:v', 'high',
  '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-movflags', '+faststart', outPath);

const ff = spawn('ffmpeg', args, { stdio: ['pipe', 'inherit', 'inherit'] });
const done = new Promise((ok, bad) => ff.on('close', c => (c === 0 ? ok() : bad(new Error('ffmpeg exited ' + c)))));
for (let f = 0; f < frames; f++) {
  await page.evaluate(t => window.draw(t), f / FPS);
  const png = await page.screenshot({ omitBackground: true, type: 'png' });
  if (!ff.stdin.write(png)) await new Promise(r => ff.stdin.once('drain', r));
}
ff.stdin.end();
await done;
await browser.close();
console.log(JSON.stringify({ out: outPath, seconds: +duration.toFixed(2), frames }));
