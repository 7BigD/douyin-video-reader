---
name: douyin-video-reader
description: Download a public Douyin video without login/cookie, then read it fast via keyframes + Chinese transcript. Use when the user sends a Douyin share link/text and asks what it says / how it works.
---

# Douyin Video Reader

Built after f2 anonymous mode returned 403 and yt-dlp needed login
cookies. Route verified 2026-12-27 on a 10:43 video (720p, complete).

## Download (no cookie, no signature)

```bash
python scripts/download_douyin.py "<分享文案或链接>" -o downloads
```

Requires only Python 3.9+ and `requests`. Optional `--ratio 540p|720p|1080p`.

- Accepts share text, `v.douyin.com` short link, `douyin.com/video/<id>`
  long link, or bare id.
- How: iesdouyin share page (mobile UA) -> `_ROUTER_DATA` ->
  `video.play_addr.uri` -> `aweme.snssdk.com/aweme/v1/play/` (no
  watermark). Never use the user's Douyin cookie/account for this.
- Public videos only. If the share page returns a risk-control shell
  (no `play_addr`), the script fails loudly: fall back to watching in
  the browser, or ask the user to send the file. Do not retry in a
  loop, do not switch to cookie-based tools without explicit say-so.

## Read fast (keyframes + transcript)

Feed the mp4 to a video-understanding pipeline, e.g.
[CommitStrip/video-understanding-skill](https://github.com/CommitStrip/video-understanding-skill)
(offline SenseVoice Chinese transcription + semantic keyframes, no API
key), or your own frame-extraction + ASR setup.

Then read the transcript first, contact sheets second, single frames
only as needed. Never present mock ASR text as real; if ASR segments
look like music hallucination, say so.

## Boundaries

- Personal reading/summarising only; do not re-upload or redistribute
  downloaded videos, do not batch-scrape authors.
- One video per request unless the user asks for more.
