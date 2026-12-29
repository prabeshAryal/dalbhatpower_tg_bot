"""Cobalt API client — written against https://github.com/imputnet/cobalt/blob/main/docs/api.md

Supports all four success statuses (`tunnel`, `redirect`, `picker`,
`local-processing`) and surfaces the structured `error.code` from failures so
callers can tell rate-limits from broken URLs.

Instance list is in ``cobalt_instances.py`` (or via the ``COBALT_INSTANCES``
env var). Each instance can carry an optional Api-Key.
"""
from __future__ import annotations

import hashlib
import json
import logging
import mimetypes
import os
import random
import re
import time
from typing import Any, Optional, Tuple
from urllib.parse import quote

import requests

from bot.services.downloaders.cobalt_instances import load_instances

log = logging.getLogger(__name__)


def _random_filename_hash() -> str:
    return hashlib.sha256(f"{time.time()}_{random.random()}".encode()).hexdigest()[:16]


# ----- TikTok title extraction (kept; cobalt picker responses don't include
# the original caption, only filenames). ---------------------------------------

class TiktokTitleExtractor:
    @staticmethod
    def fetch_video_data(url: str) -> dict[str, Any]:
        api_url = f"https://douyin.wtf/api/hybrid/video_data?url={quote(url)}&minimal=false"
        try:
            r = requests.get(api_url, headers={"accept": "application/json"}, timeout=10)
            r.raise_for_status()
            return r.json()
        except requests.RequestException as e:
            log.info("douyin.wtf TikTok title fetch failed: %s", e)
            return {}

    @staticmethod
    def extract_title(link: str) -> str:
        data = TiktokTitleExtractor.fetch_video_data(link)
        author = data.get("data", {}).get("author", {})
        nickname, uid = author.get("nickname", ""), author.get("uniqueId", "")
        post = data.get("data", {})
        title = post.get("imagePost", {}).get("title", "")
        desc = post.get("desc", "")
        cap = f"{title}\n\n{desc}" if title and desc else title or desc or "✨"
        author_line = (
            f"{nickname} ({uid})" if nickname and uid
            else nickname or uid
        )
        return f"{author_line}\n\n{cap}".strip() if author_line else cap.strip()


# ----- Main client ------------------------------------------------------------

class cobalt:
    """Cobalt v10+ JSON API client.

    Returns ``(status, caption, [files])`` where ``status`` is one of:
      * ``"tunnel"`` / ``"redirect"`` — single file (server-fetched URL)
      * ``"picker"`` — multiple media items (carousels, slideshows)
      * ``"local-processing"`` — server returned tunnel URLs the client must
        merge/remux locally; we just download every chunk as-is
      * ``False`` — every instance failed; ``caption`` may carry the error code
    """

    def __init__(self, link: str, audio: bool = False) -> None:
        self.link = link
        self.audio = audio
        self.instances = load_instances()
        if not self.instances:
            raise RuntimeError("No Cobalt instances configured — see bot/services/downloaders/cobalt_instances.py")

        if self.audio:
            self.body: dict[str, Any] = {
                "url": link,
                "downloadMode": "audio",
                "audioFormat": "mp3",
                "audioBitrate": "128",
                "filenameStyle": "pretty",
                "tiktokFullAudio": True,
            }
        else:
            self.body = {
                "url": link,
                "videoQuality": "max",
                "filenameStyle": "pretty",
                "youtubeVideoCodec": "h264",
                "youtubeVideoContainer": "mp4",
                "allowH265": True,
                "convertGif": True,
            }

    # --- title (for caption) -------------------------------------------------

    def _get_page_title(self) -> str:
        if re.match(
            r"((https?:\/\/)?(((www\.)?tiktok\.com\/@[-a-z\.A-Z0-9_]+\/(video|photo)\/\d+)|(vt\.tiktok\.com\/[-a-zA-Z0-9]+)))",
            self.link,
        ):
            return TiktokTitleExtractor.extract_title(self.link)
        if re.match(r"^(https?\:\/\/)?(www\.)?(youtube\.com|youtu\.be)\/.+$", self.link):
            try:
                r = requests.get(f"https://noembed.com/embed?url={self.link}", timeout=8)
                r.raise_for_status()
                if title := r.json().get("title"):
                    return title
            except (requests.RequestException, json.JSONDecodeError):
                pass
        try:
            r = requests.get(self.link, timeout=10)
            r.raise_for_status()
            if m := re.search(r"<title>(.*?)<\/title>", r.text, re.IGNORECASE | re.DOTALL):
                return m.group(1).strip()
        except requests.RequestException:
            pass
        return self.link

    # --- API call ------------------------------------------------------------

    def _call_api(self) -> Optional[dict]:
        """Try every configured instance (in random order) until one returns 200."""
        last_err = None
        for base, key in random.sample(self.instances, len(self.instances)):
            headers = {
                "Accept": "application/json",
                "Content-Type": "application/json",
                "User-Agent": "DalBhatPowerBot/2.1 (+cobalt-client)",
            }
            if key:
                headers["Authorization"] = f"Api-Key {key}"
            try:
                log.info("cobalt: trying %s", base)
                r = requests.post(
                    base.rstrip("/") + "/",
                    headers=headers,
                    data=json.dumps(self.body),
                    timeout=20,
                )
                if r.status_code == 200:
                    return r.json()
                # Server-rendered error path still has a JSON body for 4xx
                if r.headers.get("content-type", "").startswith("application/json"):
                    payload = r.json()
                    err = payload.get("error", {})
                    last_err = f"{base} HTTP {r.status_code} {err.get('code', '?')}"
                    log.warning("cobalt: %s", last_err)
                else:
                    last_err = f"{base} HTTP {r.status_code}"
                    log.warning("cobalt: %s", last_err)
            except requests.RequestException as e:
                last_err = f"{base} {e.__class__.__name__}: {e}"
                log.warning("cobalt: %s", last_err)
        log.error("cobalt: all instances failed (%s)", last_err)
        return None

    # --- file download (for tunnel / redirect / local-processing chunks) ----

    def _download_url(self, url: str, directory: str, hint: Optional[str] = None) -> Optional[str]:
        os.makedirs(directory, exist_ok=True)
        try:
            with requests.get(url, stream=True, timeout=30) as r:
                r.raise_for_status()

                filename = hint or _random_filename_hash()
                if cd := r.headers.get("content-disposition"):
                    if m := re.search(r'filename="?([^"]+)"?', cd):
                        filename = os.path.basename(m.group(1))

                base, ext = os.path.splitext(filename)
                if not ext:
                    ctype = r.headers.get("content-type", "").split(";")[0]
                    ext = mimetypes.guess_extension(ctype) or ".bin"
                    if ext == ".jpe":
                        ext = ".jpg"
                    filename = f"{base}{ext}"
                final_path = os.path.join(directory, filename)

                with open(final_path, "wb") as f:
                    for chunk in r.iter_content(chunk_size=64 * 1024):
                        if chunk:
                            f.write(chunk)
                return final_path
        except requests.RequestException as e:
            log.warning("cobalt: download failed (%s): %s", url, e)
            return None

    # --- public --------------------------------------------------------------

    def download(self) -> Tuple[Any, Optional[str], list[str]]:
        api = self._call_api()
        if not api:
            return False, "all_instances_failed", []

        status = api.get("status")
        if status == "error":
            code = (api.get("error") or {}).get("code", "unknown")
            log.warning("cobalt: server reported error %s", code)
            return False, code, []

        urls: list[str] = []
        target_dir = "downloads"

        if status in ("tunnel", "redirect"):
            urls.append(api["url"])
        elif status == "picker":
            urls = [item["url"] for item in api.get("picker", []) if item.get("url")]
            if audio_url := api.get("audio"):
                urls.append(audio_url)
        elif status == "local-processing":
            # `tunnel` is a list of chunk URLs the client should merge locally.
            # We download them as-is — Telegram can stream most concatenated mp4s
            # and for audio cobalt usually returns a single chunk anyway.
            urls = list(api.get("tunnel", []))
        else:
            log.warning("cobalt: unexpected status %r", status)
            return False, f"unknown_status:{status}", []

        if not urls:
            return False, "empty_response", []

        caption = self._get_page_title()
        files = [p for p in (self._download_url(u, target_dir) for u in urls) if p]
        if not files:
            return False, "all_downloads_failed", []
        return status, caption, files
