"""Cobalt API instances — edit this file (or set ``COBALT_INSTANCES`` env) to taste.

Each instance is ``(base_url, api_key_or_None)``. The downloader picks one at
random per request and falls back to the next on error, so put your most
trusted instance first.

How to add an instance:
  1. Append a tuple to ``INSTANCES``: ``("https://my.cobalt.example/", None)``
     If the instance requires an API key add it as the second item.
  2. Or set the env var (overrides this file entirely)::
         COBALT_INSTANCES="https://a.example/,https://b.example/|MYKEY"
     Pipe-separated (``url|key``) entries can carry an Api-Key.

Spec the downloader follows: https://github.com/imputnet/cobalt/blob/main/docs/api.md
"""
from __future__ import annotations

import os

# Default community instances. Replace with your own — these go up and down.
INSTANCES: list[tuple[str, str | None]] = [
    ("https://api.cobalt.blackcat.sweeux.org/", None),
    ("https://cobalt-api.meowing.de/", None),
    ("https://cobalt.tools/", None),
]


def load_instances() -> list[tuple[str, str | None]]:
    """Return the active instance list, with env override taking precedence."""
    env = os.environ.get("COBALT_INSTANCES", "").strip()
    if not env:
        return list(INSTANCES)
    parsed: list[tuple[str, str | None]] = []
    for raw in env.split(","):
        raw = raw.strip()
        if not raw:
            continue
        if "|" in raw:
            url, key = raw.split("|", 1)
            parsed.append((url.strip(), key.strip() or None))
        else:
            parsed.append((raw, None))
    return parsed
