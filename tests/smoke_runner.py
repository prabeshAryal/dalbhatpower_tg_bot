"""Interactive downloader smoke runner.

Prints a coloured pass/fail report for every URL in ``sample_urls.py``. Useful
when you want to spot-check which platforms still work without booting pytest::

    python tests/smoke_runner.py                  # all platforms
    python tests/smoke_runner.py instagram tiktok # only some

Optional flags:
    --keep   leave downloaded files on disk (default: delete)
    --json   print results as JSON instead of a table
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
import traceback
from contextlib import contextmanager
from typing import Any

# Make ``bot`` importable when run from anywhere.
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

from tests.sample_urls import SAMPLES  # noqa: E402
from tests.test_live_downloads import RESOLVERS  # noqa: E402


GREEN, RED, DIM, BOLD, RESET = "\033[32m", "\033[31m", "\033[2m", "\033[1m", "\033[0m"
if os.environ.get("NO_COLOR") or (sys.platform == "win32" and "ANSICON" not in os.environ):
    GREEN = RED = DIM = BOLD = RESET = ""

# Some Windows consoles still default to cp1252 — make sure non-ASCII never crashes us.
def _safe(s: str) -> str:
    enc = getattr(sys.stdout, "encoding", "") or "ascii"
    try:
        s.encode(enc)
        return s
    except UnicodeEncodeError:
        return s.encode("ascii", "replace").decode("ascii")


_OK_MARK = _safe("✓") if _safe("✓") == "✓" else "OK"
_FAIL_MARK = _safe("✗") if _safe("✗") == "✗" else "X "


@contextmanager
def _scratch_cwd():
    here = os.getcwd()
    scratch = os.path.join(here, ".smoke_scratch")
    os.makedirs(scratch, exist_ok=True)
    os.chdir(scratch)
    try:
        yield scratch
    finally:
        os.chdir(here)


def _run_one(platform: str, url: str, keep: bool) -> dict[str, Any]:
    if platform not in RESOLVERS:
        return {"platform": platform, "url": url, "ok": False, "error": "no resolver"}
    started = time.monotonic()
    try:
        with _scratch_cwd() as scratch:
            status, caption, files = RESOLVERS[platform](url)
            sizes = [os.path.getsize(f) for f in files if os.path.exists(f)]
            ok = bool(status) and bool(files) and all(s > 0 for s in sizes)
            result: dict[str, Any] = {
                "platform": platform,
                "url": url,
                "ok": ok,
                "status": status,
                "files": len(files),
                "bytes": sum(sizes),
                "caption": (caption or "")[:80],
                "elapsed": round(time.monotonic() - started, 2),
            }
            if not keep:
                shutil.rmtree(os.path.join(scratch, "downloads"), ignore_errors=True)
            return result
    except Exception as e:
        return {
            "platform": platform,
            "url": url,
            "ok": False,
            "error": f"{e.__class__.__name__}: {e}",
            "trace": traceback.format_exc(limit=2),
            "elapsed": round(time.monotonic() - started, 2),
        }


def _print_row(r: dict[str, Any]) -> None:
    mark = f"{GREEN}{_OK_MARK}{RESET}" if r.get("ok") else f"{RED}{_FAIL_MARK}{RESET}"
    head = f"{mark} {BOLD}{r['platform']:<14}{RESET}"
    if r.get("ok"):
        mb = r["bytes"] / 1024 / 1024
        meta = f"{r['files']} file(s), {mb:.2f} MB, {r['elapsed']}s"
        print(_safe(f"{head} {DIM}{r['url'][:70]}{RESET}\n     {meta}"))
        if r.get("caption"):
            print(_safe(f"     {DIM}{r['caption']}{RESET}"))
    else:
        err = r.get("error") or f"status={r.get('status')!r} files={r.get('files', 0)}"
        print(_safe(f"{head} {DIM}{r['url'][:70]}{RESET}\n     {RED}{err}{RESET}"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("platforms", nargs="*", help="restrict to these platforms")
    parser.add_argument("--keep", action="store_true", help="keep downloaded files")
    parser.add_argument("--json", action="store_true", help="emit JSON output")
    args = parser.parse_args()

    targets = list(args.platforms) if args.platforms else list(SAMPLES.keys())
    cases: list[tuple[str, str]] = []
    for p in targets:
        for s in SAMPLES.get(p, []):
            cases.append((p, s.url))

    if not cases:
        print("No URLs to test. Add some to tests/sample_urls.py.")
        return 1

    results = [_run_one(p, u, args.keep) for p, u in cases]

    if args.json:
        print(json.dumps(results, indent=2, ensure_ascii=False))
    else:
        print(_safe(f"\n{BOLD}Downloader smoke report -- {len(results)} URL(s){RESET}\n"))
        for r in results:
            _print_row(r)
        ok = sum(1 for r in results if r.get("ok"))
        print(_safe(f"\n{BOLD}{ok}/{len(results)} passed{RESET}\n"))

    return 0 if all(r.get("ok") for r in results) else 2


if __name__ == "__main__":
    sys.exit(main())
