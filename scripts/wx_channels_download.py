#!/usr/bin/env python3
"""Download a WeChat Channels video from a https://weixin.qq.com/sph/... share link."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

#DEFAULT_PARSER = "https://sph.litao.workers.dev/api/fetch_video_profile"
DEFAULT_PARSER = "https://v.mtotech.com/api/resolve"
SPH_URL_RE = re.compile(r"^https://weixin\.qq\.com/sph/[A-Za-z0-9]+$")
UNSAFE_FILENAME_RE = re.compile(r"[\\/:*?\"<>|\s]+")


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="wx-channels-download",
        description="Download WeChat Channels videos from https://weixin.qq.com/sph/... share links.",
    )
    parser.add_argument("--url", required=True, help="WeChat Channels share URL, e.g. https://weixin.qq.com/sph/xxx")
    parser.add_argument("--output", help="Output mp4 path. Defaults to ~/Downloads/<description>.mp4")
    parser.add_argument("--quality", default="h264", choices=("h264", "h265"), help="Video codec to download. Default: h264")
    parser.add_argument("--parser", default=DEFAULT_PARSER, help=f"Parser endpoint. Default: {DEFAULT_PARSER}")
    parser.add_argument("--json", action="store_true", help="Print parsed metadata as JSON after download")
    parser.add_argument("--dry-run", action="store_true", help="Resolve the video URL but do not download")
    return parser.parse_args(argv)


def validate_share_url(url: str) -> None:
    if not SPH_URL_RE.match(url):
        raise ValueError("Expected a WeChat Channels share URL like https://weixin.qq.com/sph/xxx")


def fetch_profile(parser_url: str, share_url: str) -> dict[str, Any]:
    validate_share_url(share_url)
    body = json.dumps({"url": share_url}).encode("utf-8")
    request = urllib.request.Request(
        parser_url,
        data=body,
        headers={
            "content-type": "application/json",
            "user-agent": "Mozilla/5.0 wx-channels-download/0.1",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=45) as response:
            payload = response.read()
            status = response.status
    except urllib.error.HTTPError as exc:
        payload = exc.read()
        status = exc.code
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Parser request failed: {exc.reason}") from exc

    try:
        data = json.loads(payload.decode("utf-8"))
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Parser returned non-JSON response: HTTP {status}") from exc

    if status < 200 or status >= 300:
        raise RuntimeError(data.get("error") or data.get("errMsg") or f"Parser returned HTTP {status}")
    err_code = data.get("errCode")
    if err_code not in (None, 0):
        raise RuntimeError(f"Parser errCode={err_code}: {data.get('errMsg') or 'unknown error'}")
    return data



def select_video(profile: dict[str, Any], quality: str) -> dict[str, Any]:
    data = profile.get("data", {})

    if not isinstance(data, dict):
        raise RuntimeError("Parser response is missing data")

    if profile.get("ok") is False:
        raise RuntimeError(f"Parser error: {profile}")

    video_url = (
        data.get("h265_url") if quality == "h265"
        else data.get("h264_url")
    )

    if not video_url:
        raise RuntimeError(f"No {quality} video URL found")

    return {
        "url": video_url,
        "quality": quality,
        "description": data.get("description", ""),
        "author": data.get("author", ""),
        "createTime": data.get("created_at", 0),
        "coverUrl": data.get("cover_url", ""),
        "stats": data.get("stats", {}),
        "mediaType": data.get("media_type"),
    }



def sanitize_filename(value: str) -> str:
    name = UNSAFE_FILENAME_RE.sub("_", value.strip()).strip("._-")
    return (name[:64] if len(name) > 64 else name) or str(int(time.time()))


def default_output_path(video: dict[str, Any]) -> Path:
    stem = sanitize_filename(video.get("description") or str(video.get("createTime") or int(time.time())))
    return Path.home() / "Downloads" / f"{stem}.mp4"


def download_file(url: str, output_path: Path) -> int:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = output_path.with_name(f"{output_path.name}.part-{os.getpid()}")
    request = urllib.request.Request(url, headers={"user-agent": "Mozilla/5.0 wx-channels-download/0.1"})
    try:
        with urllib.request.urlopen(request, timeout=120) as response, tmp_path.open("wb") as file:
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                file.write(chunk)
        tmp_path.replace(output_path)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise

    size = output_path.stat().st_size
    if size == 0:
        raise RuntimeError(f"Downloaded file is empty: {output_path}")
    return size


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    profile = fetch_profile(args.parser, args.url)
    video = select_video(profile, args.quality)
    output = Path(args.output).expanduser().resolve() if args.output else default_output_path(video)

    result = {
        "sourceUrl": args.url,
        "output": str(output),
        "bytes": 0,
        **video,
    }
    if not args.dry_run:
        result["bytes"] = download_file(video["url"], output)

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"Author: {result['author'] or '(unknown)'}")
        print(f"Description: {result['description'] or '(empty)'}")
        print(f"Quality: {result['quality']}")
        if args.dry_run:
            print(f"Video URL: {result['url']}")
        else:
            print(f"Downloaded: {result['output']} ({result['bytes']} bytes)")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        raise SystemExit(1)
