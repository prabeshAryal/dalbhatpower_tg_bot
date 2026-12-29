"""Pytest harness for real-URL downloader smoke tests.

Skipped by default (network heavy). Run explicitly::

    pytest -m network tests/test_live_downloads.py -v

Each platform has its own resolver so a failure points at exactly the right
downloader. URLs come from ``tests/sample_urls.py`` — edit there, not here.
"""
from __future__ import annotations

import os
import shutil

import pytest

from tests.sample_urls import SAMPLES, Sample

pytestmark = pytest.mark.network


# --- Resolvers: one per platform; return (status, caption, files) ----------

def _cobalt_video(url: str):
    from bot.services.downloaders.cobalt import cobalt
    return cobalt(url, audio=False).download()


def _cobalt_audio(url: str):
    from bot.services.downloaders.cobalt import cobalt
    return cobalt(url, audio=True).download()


def _ytdlp_video(url: str):
    from bot.services.downloaders.ytdlp import theOPDownloader
    cap, fname, ok = theOPDownloader().download_video(url)
    return ((ok and "ok") or False, cap, [fname] if ok else [])


def _instagram(url: str):
    from bot.services.downloaders.cobalt import cobalt
    status, caption, files = cobalt(url, audio=False).download()
    if status:
        return status, caption, files
    # Fall back to playwright/instaloader path
    from bot.services.downloaders.instagram import ig_dlp
    import asyncio
    return asyncio.get_event_loop().run_until_complete(ig_dlp(url).download())


def _tiktok(url: str):
    from bot.services.downloaders.tiktok import tt_dlp
    return tt_dlp(url).download()


def _twitter(url: str):
    from bot.services.downloaders.twitter import Twitter
    return Twitter().get_tweet(url)


def _reddit(url: str):
    from bot.services.downloaders.reddit import Reddit
    return Reddit(url).main()


def _facebook(url: str):
    # Now via cobalt
    return _cobalt_video(url)


def _terabox(url: str):
    from bot.services.downloaders.terabox import terabox_dlp
    return terabox_dlp(url)


def _generic(url: str):
    from bot.services.downloaders.generic import FileDownloader
    ok, caption, fname = FileDownloader().download_file(url)
    return ((ok and "ok") or False, caption, [fname] if (ok and fname) else [])


RESOLVERS = {
    "youtube": _cobalt_video,
    "youtube_audio": _cobalt_audio,
    "instagram": _instagram,
    "tiktok": _tiktok,
    "twitter": _twitter,
    "reddit": _reddit,
    "facebook": _facebook,
    "terabox": _terabox,
    "generic_file": _generic,
}


def _make_id(platform: str, sample: Sample) -> str:
    short_url = sample.url.replace("https://", "").replace("http://", "")[:40]
    return f"{platform}-{sample.kind}-{short_url}"


def _all_cases():
    cases = []
    for platform, group in SAMPLES.items():
        for s in group:
            cases.append(pytest.param(platform, s, id=_make_id(platform, s)))
    return cases


@pytest.fixture(autouse=True)
def _clean_downloads(tmp_path, monkeypatch):
    """Run each test with a fresh ``downloads/`` directory inside ``tmp_path``."""
    monkeypatch.chdir(tmp_path)
    yield
    shutil.rmtree(tmp_path / "downloads", ignore_errors=True)


@pytest.mark.parametrize(("platform", "sample"), _all_cases() or [pytest.param("none", None, marks=pytest.mark.skip(reason="no URLs in sample_urls.py"))])
def test_download(platform, sample):
    """Each (platform, URL) pair must produce at least one file on disk."""
    if sample is None:
        pytest.skip("no URLs configured for this platform")
    status, caption, files = RESOLVERS[platform](sample.url)

    assert status, f"{platform} downloader returned status={status!r} caption={caption!r}"
    assert files, f"{platform} returned status={status!r} but no files"
    for f in files:
        assert os.path.exists(f), f"reported file does not exist: {f}"
        assert os.path.getsize(f) > 0, f"file is empty: {f}"
