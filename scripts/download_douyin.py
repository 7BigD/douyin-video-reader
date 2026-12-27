#!/usr/bin/env python3
"""Download a public Douyin video without login/cookie/signature.

Route (verified 2026-12-27):
  share text / short link / long link
    -> numeric aweme id
    -> GET iesdouyin.com/share/video/<id>/ with mobile UA
    -> parse window._ROUTER_DATA, take video.play_addr.uri
    -> GET aweme.snssdk.com/aweme/v1/play/?video_id=<uri>&ratio=720p
       (play = no watermark; playwm = watermarked)
    -> save mp4, verify with ffprobe if available

No account cookie is used. Public videos only. If the share page stops
rendering play_addr (risk-control shell page), this fails loudly instead
of guessing.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

import requests

MOBILE_UA = (
    "Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/116.0.0.0 Mobile Safari/537.36"
)
HEADERS = {"User-Agent": MOBILE_UA, "Referer": "https://www.iesdouyin.com/"}


def get_with_retry(session, url, **kw):
    import time
    kw.setdefault("timeout", 60)
    last = None
    for attempt in range(3):
        try:
            return session.get(url, headers=HEADERS, **kw)
        except requests.RequestException as e:
            last = e
            time.sleep(3 * (attempt + 1))
    raise last


def extract_aweme_id(text: str, session: requests.Session) -> str:
    m = re.search(r"douyin\.com/video/(\d+)", text)
    if m:
        return m.group(1)
    m = re.search(r"https?://v\.douyin\.com/[\w-]+/?", text)
    if m:
        r = get_with_retry(session, m.group(0), allow_redirects=True)
        m2 = re.search(r"/video/(\d+)", r.url)
        if m2:
            return m2.group(1)
        raise SystemExit(f"短链重定向后没找到 video id: {r.url}")
    m = re.search(r"\b(\d{15,20})\b", text)
    if m:
        return m.group(1)
    raise SystemExit("输入里没找到抖音链接或视频 id")


def fetch_share_page(aweme_id: str, session: requests.Session) -> dict:
    url = f"https://www.iesdouyin.com/share/video/{aweme_id}/"
    r = get_with_retry(session, url)
    r.raise_for_status()
    m = re.search(r"window\._ROUTER_DATA\s*=\s*(\{.*?\})\s*</script>",
                  r.text, re.S)
    if not m:
        # Fallback: pull uri/title straight from the HTML.
        uri = re.search(r'"play_addr":\{"uri":"([^"]+)"', r.text)
        if not uri:
            raise SystemExit(
                "share 页没渲染 play_addr（可能被风控或接口已变），"
                "改走浏览器观看或让用户发文件")
        return {"uri": uri.group(1), "desc": "", "author": ""}
    data = json.loads(m.group(1))
    try:
        item = (data["loaderData"]["video_(id)/page"]
                ["videoInfoRes"]["item_list"][0])
    except (KeyError, IndexError, TypeError):
        uri = re.search(r'"play_addr":\{"uri":"([^"]+)"', r.text)
        if not uri:
            raise SystemExit("share 页结构变了，没找到 play_addr.uri")
        return {"uri": uri.group(1), "desc": "", "author": ""}
    return {
        "uri": item["video"]["play_addr"]["uri"],
        "desc": item.get("desc", ""),
        "author": (item.get("author") or {}).get("nickname", ""),
        "duration_ms": (item.get("video") or {}).get("duration"),
    }


def download(uri: str, out: Path, ratio: str, session: requests.Session):
    url = (f"https://aweme.snssdk.com/aweme/v1/play/"
           f"?video_id={uri}&ratio={ratio}&line=0")
    with session.get(url, headers=HEADERS, timeout=60, stream=True) as r:
        r.raise_for_status()
        total = 0
        with open(out, "wb") as f:
            for chunk in r.iter_content(chunk_size=1 << 16):
                f.write(chunk)
                total += len(chunk)
    return total


def probe(path: Path):
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries",
             "format=duration,size", "-of", "json", str(path)],
            capture_output=True, text=True, timeout=30)
        fmt = json.loads(out.stdout)["format"]
        return float(fmt["duration"]), int(fmt["size"])
    except Exception:
        return None, path.stat().st_size


def main():
    ap = argparse.ArgumentParser(description="抖音公开视频免登录下载")
    ap.add_argument("input", help="分享文案 / 短链 / 长链 / 视频id")
    ap.add_argument("-o", "--out-dir", default="downloads")
    ap.add_argument("--ratio", default="720p",
                    choices=["540p", "720p", "1080p"])
    args = ap.parse_args()

    session = requests.Session()
    aweme_id = extract_aweme_id(args.input, session)
    info = fetch_share_page(aweme_id, session)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"douyin-{aweme_id}.mp4"
    size = download(info["uri"], out, args.ratio, session)
    duration, probed_size = probe(out)
    print(json.dumps({
        "aweme_id": aweme_id,
        "author": info["author"],
        "desc": info["desc"],
        "file": str(out.resolve()),
        "bytes": size,
        "duration_s": duration,
    }, ensure_ascii=False, indent=2))
    if duration is None:
        print("警告: ffprobe 读不出时长，文件可能不完整", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
