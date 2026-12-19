# Hear About AI: content automation

This repo makes and publishes posts for the **Hear About AI** Instagram account (@hearaboutai)
and Facebook Page. Topics: AI and its use in every industry (finance, health, law, gaming,
education, tax, creative work...), consumer tech, gaming, big tech companies and their CEOs.
Audience: mostly US. Tone: clear, curious, plain English, never hype or clickbait lies.

## Accounts and access

| | ID |
|---|---|
| Facebook Page "Hear About AI" | `1552206884649352` |
| Instagram @hearaboutai | `17841438395203333` |

- The Meta System User token is a network secret on the cloud environment **haa-automation**.
  The proxy adds it to requests to `graph.facebook.com`. It is not in any file or variable.
- `hap/graph.py` fetches the Page token at runtime. **Never print, log or save any token.**
- Instagram allows 100 API posts per 24 hours. We post 4 Reels a day (the owner may raise this later).
- Times: the owner works in Indian time (IST, UTC+5:30). Runs are at 3:11 am, 7:11 am, 6:11 pm and 10:11 pm IST
  (7:41 am, 11:41 am, 4:41 pm and 8:41 pm US Eastern). Always talk to the owner in IST.

## Repo map

| Path | What |
|---|---|
| `brand/` | Logo, fonts (Sora, Inter), colours (`brand.json`), halftone textures |
| `brand/music/` | Free background music for silent clips (CC BY 4.0, `manifest.json` lists moods) |
| `hap/photoclip.py` | Turns 1 to 4 official photos into a moving clip (photo Reels) |
| `hap/clip.py` | Downloads official YouTube clips with yt-dlp (retries, optional sign in cookies) |
| `hap/music.py` | Keeps the clip's sound or adds library music; blocks silent Reels |
| `render/reel.html`, `render/render-reel.mjs` | Reel template and renderer (1080x1920 MP4) |
| `render/carousel.html`, `render/render-carousel.mjs` | Carousel template and renderer (1080x1350 JPEG) |
| `hap/post.py` | Render, check caption, publish to Instagram then Facebook |
| `hap/publish.py`, `hap/graph.py` | Graph API publishing code |
| `config/automation.json` | `"enabled": false` pauses all posting |
| `samples/` | Approved example specs, captions and assets |
| `docs/competitor-analysis-getintoai.md` | What works for the biggest page in this niche |

## Brand rules (approved templates, do not redesign during runs)

- Colours: background `#050608`, text `#F2EFEA`, accent `#9CC8DA`. Accent words in specs are written `*like this*`.
- Reel background is **solid black** (`#050608`), no dot texture (the owner's choice). Do not add `"texture"` to specs.
- **No sources, credits or URLs on images or videos.** Sources go only in the caption.
- Reels: real footage. Use `"layout": "clip"`: logo, optional kicker, headline above the clip,
  1 to 4 short captions (`beats`) under it. Keep Reels **10 to 30 seconds**.
- Carousels: 5 to 8 slides. Slide 1 a real photo cover, then content slides, last slide `{"type":"follow"}`.
- Headlines: one sentence, under about 16 words, 1 to 3 accent words.

---

# Scheduled posting run

Each scheduled run makes and publishes **exactly one Reel**, then stops. Work in a fresh folder
`runs/<YYYYMMDD-HHMM>-<slug>/` (git ignored). Do not edit code, commit or push during a run.

### 0. Setup
```bash
python3 -c "import json;print(json.load(open('config/automation.json'))['enabled'])"   # false: stop now
pip install -q -U "yt-dlp[default]" 2>/dev/null || true   # yt-dlp plus its JavaScript helper
python3 -m hap.post --recent        # what we already posted: never repeat a story
```

### 1. Find candidate stories (free sources)
- **Google News RSS** (works without keys), last 24 hours, several queries, for example:
  `curl -s "https://news.google.com/rss/search?q=<query>+when:1d&hl=en-US&gl=US&ceid=US:en"`
  Queries: `artificial intelligence`, `OpenAI OR Anthropic OR Gemini OR Meta AI`, `NVIDIA OR Apple OR Microsoft OR Tesla`,
  `AI gaming OR video game`, `AI finance OR AI banking OR AI tax`, `AI healthcare`, `robot OR humanoid`, `AI startup funding`.
- **Hacker News** top stories: `https://hacker-news.firebaseio.com/v0/topstories.json` then `/v0/item/<id>.json`.
- **Official company blogs and newsrooms** (blog.google, openai.com/news, anthropic.com/news, nvidianews.nvidia.com,
  apple.com/newsroom, about.fb.com/news, microsoft.com/en-us/research/blog, etc.).
- **Official YouTube channels** (list with `yt-dlp --js-runtimes node --flat-playlist --playlist-end 8 --print "%(id)s | %(title)s | %(duration)s" https://www.youtube.com/@<channel>/videos`):
  `@Google`, `@googledeepmind`, `@OpenAI`, `@anthropic-ai`, `@NVIDIA`, `@Apple`, `@Microsoft`, `@Meta`, `@BostonDynamics`, `@Tesla`, `@Samsung`.
- Reddit, X and Bluesky are **blocked** from this environment without accounts. Do not try to get around that.

### 2. Pick one story
- Fresh (published in the last 36 hours), and interesting to a broad audience: big launches, CEO news, lawsuits,
  money, jobs, "AI in industry X" stories, gaming and consumer tech.
- **Fact check: confirmed by at least 2 reliable outlets (Reuters, AP, Bloomberg, CNBC, NYT, WSJ, BBC, The Verge,
  TechCrunch, Wired, Axios, CNN...) or by the company's own announcement.**
  Ignore "AI daily digest" sites and blogs that summarise other sources: they have published made up stories.
- Not already posted (compare with `--recent`), and not the same company or topic as the last 3 posts.
- It must have an **official video clip or official photos** (step 3): we post Reels only, and a photo Reel is fine
  when there is no video. A story with neither is skipped. If nothing qualifies, **post nothing** and say why.

### 3. Get the visual (allowed sources only)
Allowed: the company's own images and videos (blog posts, newsroom, press kit, official YouTube channel),
government and public domain images, Wikimedia Commons files with a free licence (public domain, CC0, CC BY, CC BY-SA),
company logos from the `simple-icons` npm package.
**Not allowed:** photos from news articles (usually Getty, AP, Reuters, AFP, Bloomberg), stock photo sites,
and other creators' videos.

**Where to get the clip, in this order** (stop at the first that works):
1. **Official YouTube channel** with `hap.clip` (below). Signed in with `YT_COOKIES`, so it usually works, and these
   videos have real sound. Check this first.
2. **Newsroom or blog video files:** find `.mp4` links in the announcement page HTML (`curl -sL -A "Mozilla/5.0" <url> | grep -o 'https[^"]*\.mp4'`).
   Also the company's media pages (nvidianews.nvidia.com/multimedia, apple.com/newsroom, news.samsung.com, blog.google,
   openai.com/news, anthropic.com/news). These files are often silent: that is fine, music is added.
3. **Vimeo** when the company's own page links a Vimeo video: `yt-dlp -o clip.mp4 <vimeo url>` (then trim with ffmpeg).
4. **Wikimedia Commons videos** with a free licence: the Commons search below with `gsrsearch=<terms> filetype:video`
   (NASA, government and conference videos). On HTTP 429 wait 60 seconds and try once more.
5. **No video anywhere: make a photo Reel.** Take 2 to 4 official photos (the announcement page, newsroom, press kit;
   press images there are fine even when they show a partner's product) or free licence Commons photos, then
   `python3 -m hap.photoclip runs/<folder>/clip.mp4 --seconds 18 a.jpg b.jpg c.jpg`
   It makes a slow zoom slideshow sized for the Reel; use it as the spec's video `src`. Music is added automatically.
   Use photos at least 1200 pixels wide, look at the frames, and in the caption write `Images: <company>` instead of `Video:`.
- YouTube clip (official channel only), best 10 to 30 seconds, with yt-dlp through the wrapper:
  `python3 -m hap.clip <url> 00:12 00:38 runs/<folder>/clip.mp4`  (this is source 1 above)
  It waits and retries if YouTube shows its bot check, and signs in with `YT_COOKIES` if the environment has it.
  Exit code 3 means YouTube blocked every try (or the cookies expired): go on to source 2, and say in the report
  that YouTube was blocked so the owner can refresh `YT_COOKIES`. Never try to get around the bot check another way (proxies, token tools, or any account other than `YT_COOKIES`).
- Wikimedia Commons search (send a User-Agent or you get HTTP 429):
  `curl -s -G -A "HearAboutAIBot/0.1 (https://www.instagram.com/hearaboutai/)" https://commons.wikimedia.org/w/api.php --data-urlencode "action=query" --data-urlencode "format=json" --data-urlencode "generator=search" --data-urlencode "gsrnamespace=6" --data-urlencode "gsrlimit=5" --data-urlencode "gsrsearch=<terms>" --data-urlencode "prop=imageinfo" --data-urlencode "iiprop=url|size|extmetadata" --data-urlencode "iiurlwidth=1600"`
  Check `LicenseShortName` in the result.
- Logos: `npm pack simple-icons` then use `package/icons/<name>.svg`.
- Look at the visual before using it (extract a frame with ffmpeg and view it).

### 4. Format: Reel
- **Reels only** (the owner's choice, December 2026). Do not post carousels; the carousel template is kept for later.
- **Every Reel has sound.** `hap.post` handles it automatically (`hap/music.py`):
  - The clip has sound: the original sound is kept.
  - The clip is silent: a background track from `brand/music/` is added and its credit line
    (`Music: "<title>" by Kevin MacLeod (incompetech.com), licensed under CC BY 4.0`) is put in the caption
    under the `Source:`/`Video:`/`Images:` lines. Do not remove that line: the licence requires it.
  - It refuses to publish a render that is silent.
  - To match the story, set `"music_mood"` in the spec: `tech`, `upbeat`, `launch`, `consumer`, `gaming`, `playful`,
    `uplifting`, `health`, `education`, `dramatic`, `big news`, `serious`, `legal`, `security`, `chill`, `energetic`,
    `robots`, `business`, `finance`, `epic`, `space`, `calm`, `jobs`, `mysterious`, `research`, `futuristic`
    (see `brand/music/manifest.json`). Or set `"music": "<path>"` to pick one file.
  - Prefer clips with their own sound (official YouTube videos usually have it). Never use music from other
    sources (Instagram sounds, songs, other creators' audio).

### 5. Write the spec
Reel (`samples/2026-12-17-gemini-agent-reel.json` is the approved example):
```json
{ "layout": "clip", "kicker": "NEW", "headline": "... *accent* ...",
  "media": { "type": "video", "src": "clip.mp4" }, "music_mood": "tech", "duration": 18.0,
  "beats": [ { "text": "... *accent* ...", "seconds": 6.0 } ] }
```
Kickers: `JUST IN`, `NEW`, `BREAKING` (only for truly big news), `WATCH`, or none. `duration` = clip length.
Beats should add up to the duration.

Carousel (`samples/2026-12-17-states-sue-ai-labs.json` is the approved example): slide types `cover`
(`image`, `headline`, `kicker`, `focus`), content (`label`, `title`, `body` list, `bullets` list, `logos` list), `follow`.

### 6. Write the caption (`caption.txt`)
House rules, checked automatically by `hap.post` (a caption that breaks them is rejected):
- **150 to 300 words**, detailed and factual. Every claim must be in your sources.
- **No emojis. No dashes of any kind** (no `-`, en dash or em dash). Rephrase hyphenated words: "high risk", "to do list".
- 8 to 20 hashtags, at most 15 @mentions.

Structure:
1. Hook: one or two sentences that say what happened and why it matters.
2. Two to four short paragraphs of detail: who, what, when, where, numbers, quotes.
3. One paragraph on why it matters or what happens next.
4. A question for the comments.
5. `Source: <outlet>, <outlet>` and `Video: <company>` (or `Images: <company>` for a photo Reel).
6. `Follow @hearaboutai for everything happening in AI and tech, every day.`
7. @mentions of the companies or people involved. Check each one first with
   `python3 -m hap.post --handles <handle> <handle>` and only use handles that return a number.
8. Hashtags on the last line: broad (`#artificialintelligence #ai #technology #tech #technews #ainews`) plus specific ones.

### 7. Check, then publish
```bash
python3 -m hap.post runs/<folder>/spec.json --caption runs/<folder>/caption.txt --dry-run
```
For a Reel the output shows `"sound"`: the original sound, or which music track it added (the credit line is
added to the caption for you; the final caption is in `*.final.caption.txt`). Publish with your own `caption.txt`.
Look at 2 or 3 frames or slides from `out/`, fix anything that looks wrong (text overflow, black clip, bad crop). Then:
```bash
python3 -m hap.post runs/<folder>/spec.json --caption runs/<folder>/caption.txt
```
It publishes to Instagram first, then Facebook. If Instagram fails, retry once at most. A Facebook failure is reported
in `fb_error` and does not need a retry.

### 8. Report
End with: the story, the format, the Instagram link from the output, and the Facebook result.
If nothing was posted, say why.
