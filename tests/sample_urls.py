"""Real URLs to exercise each downloader against.

**Edit this file** with links you actually want to verify. Then run::

    python tests/smoke_runner.py            # interactive coloured report
    pytest -m network tests/test_live_downloads.py   # pytest assertions

Each entry is a ``Sample(url, kind, note)`` where ``kind`` is one of
``video``, ``photo``, ``audio``, ``carousel``, ``story``, ``reel``, ``file``.
Add as many per platform as you like.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Sample:
    url: str
    kind: str = "video"
    note: str = ""


# ---------------------------------------------------------------------------
# Edit below — add/remove URLs you care about.
# ---------------------------------------------------------------------------

SAMPLES: dict[str, list[Sample]] = {
    "youtube": [
        Sample("https://www.youtube.com/shorts/GghcMgthZ94", "video", "Ambush Short"),
        Sample("https://youtu.be/tVs5gi5vw6w", "video", "Hulaki Full Video"),
    ],
    "youtube_audio": [
        Sample("https://youtu.be/TrPvQvbp3Cg", "audio", "Rick Roll – mp3 extract"),
    ],
    "instagram": [
        # Replace with public posts you actually want to verify.
        Sample("https://www.instagram.com/p/DXwQP5Ykz2X/", "post"),
        Sample("https://www.instagram.com/reel/DXg1m9Bk5Sh/", "video"),
        Sample("https://www.instagram.com/reel/DT5lcZCkoqr/", "reel"),
        Sample("https://www.instagram.com/p/DWglNogEiKs/", "carousel"),
    ],
    "tiktok": [
        # Sample("https://www.tiktok.com/@user/video/1234567890", "video"),
        # Sample("https://www.tiktok.com/@user/photo/1234567890", "carousel"),
    ],
    "twitter": [
        # Sample("https://twitter.com/elonmusk/status/1234567890", "video"),
        # Sample("https://x.com/user/status/1234567890", "photo"),
    ],
    "reddit": [
        Sample("https://www.reddit.com/r/NepalSocial/comments/1t4bm7c/this_is_so_weird_to_say_but_i_feel_so_guilty_to/?utm_source=share&utm_medium=web3x&utm_name=web3xcss&utm_term=1&utm_content=share_button", "text", "Reddit text post"),
        Sample("https://www.reddit.com/r/Nepal/comments/1t443pw/is_this_npr_30_or_ic_30_shopkeeper_charged_me_npr/", "photo", "Reddit photo post"),
        Sample("https://www.reddit.com/r/Nepal360/comments/1t3o3bc/this_girl_is_a_pro_ragebaiter_i_feel_pity_for_her/?utm_source=share&utm_medium=web3x&utm_name=web3xcss&utm_term=1&utm_content=share_button", "video", "Reddit video post"),
    ],
    "facebook": [
        # Routed through cobalt now (SnapSave was removed).
        Sample("https://www.facebook.com/share/r/182FMBh23m/", "reels", "Facebook Reels"),
        Sample("https://www.facebook.com/share/p/1CUUmWyFEr/", "post", "Facebook photo post"),

    ],
    "terabox": [
        # Sample("https://www.terabox.com/sharing/link?surl=abc", "file"),
    ],
    "generic_file": [
        Sample(
            "https://upload.wikimedia.org/wikipedia/commons/thumb/4/47/PNG_transparency_demonstration_1.png/280px-PNG_transparency_demonstration_1.png",
            "photo", "Direct PNG from Wikimedia",
        ),
        Sample(
            "https://download.samplelib.com/mp4/sample-5s.mp4",
            "video", "Tiny mp4 sample",
        ),
        Sample(
            "https://download.samplelib.com/mp3/sample-3s.mp3",
            "audio", "Tiny mp3 sample",
        ),
    ],
}


def all_samples() -> list[tuple[str, Sample]]:
    """Flatten into ``[(platform, sample), …]`` for parametrized iteration."""
    return [(p, s) for p, group in SAMPLES.items() for s in group]


def samples_for(platform: str) -> list[Sample]:
    return list(SAMPLES.get(platform, []))
