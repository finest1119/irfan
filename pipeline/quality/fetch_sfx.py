"""Fetch the real recorded SFX library (CC0 / public domain) listed in pipeline/quality/sfx_library.json.

Stdlib only (urllib, zipfile, hashlib), pathlib paths, works on Windows and macOS, resumable: files already on
disk with the right sha256 are skipped, so re-running after a network drop only fetches what is missing.
Archives (Kenney zips, OpenGameArt zips) are treated as untrusted data: only the listed audio members are read,
written under their listed path, and verified; nothing inside an archive is executed.

The audio goes to assets/sfx/<source>/... (git-ignored). pipeline/quality/sfx.py uses whatever is present and
falls back to synthesis for any kind with no sample, so a partial fetch is safe.

Usage (from the repo root, any Python 3.8+):
  python pipeline/quality/fetch_sfx.py              # fetch everything missing or changed
  python pipeline/quality/fetch_sfx.py --check      # report only (exit 1 if anything is missing/bad)
  python pipeline/quality/fetch_sfx.py --only commons,kenney   # entries whose id/source contains a term
  python pipeline/quality/fetch_sfx.py --dest DIR   # audio folder instead of <repo>/assets/sfx
  python pipeline/quality/fetch_sfx.py --record     # (maintainers) write sha256/bytes of files on disk
"""
import argparse
import hashlib
import http.cookiejar
import io
import json
import re
import sys
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
LIBRARY = HERE / "sfx_library.json"
# Wikimedia asks automated clients for a descriptive User-Agent; this is a generic one (no personal details).
UA = "reel-sfx-fetcher/1.0 (python urllib)"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _opener():
    return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))


def _get(op, url, referer=None, timeout=300):
    hdr = {"User-Agent": UA}
    if referer:
        hdr["Referer"] = referer
    last = None
    for attempt in range(6):
        try:
            return op.open(urllib.request.Request(url, headers=hdr), timeout=timeout).read()
        except urllib.error.HTTPError as e:
            last = e
            if e.code not in (429, 500, 502, 503, 504):
                raise
            try:
                wait = int(e.headers.get("Retry-After") or 0)
            except ValueError:
                wait = 0
            time.sleep(max(wait, 20 * (attempt + 1)))        # upload.wikimedia.org rate-limits bursts (429)
            continue
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            last = e
        time.sleep(5 * (attempt + 1))
    raise IOError("giving up on %s: %s" % (url, last))


def download(url):
    """Bytes of url. 'kenney-signed:<slug>' asks kenney.nl for a fresh signed link (the site's free
    'Continue without donating' flow, no login), same as tools/fetch_cc0.py."""
    op = _opener()
    if not url.startswith("kenney-signed:"):
        return _get(op, url)
    slug = url.split(":", 1)[1]
    page = "https://kenney.nl/assets/" + slug
    html = _get(op, page, timeout=60).decode("utf-8", "replace")
    m = re.search(r"data-download-id=['\"]([0-9a-f]+)['\"]", html)
    if not m:
        raise IOError("no download id on " + page)
    data = json.loads(_get(op, "https://kenney.nl/download-link/" + m.group(1), referer=page, timeout=60).decode("utf-8"))
    if not data.get("url"):
        raise IOError("kenney returned no signed url for " + slug)
    return _get(op, data["url"], referer=page)


def safe_target(dest, rel):
    p = (dest / rel).resolve()
    if dest.resolve() not in p.parents:
        raise ValueError("unsafe path in library: %r" % rel)
    return p


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--only")
    ap.add_argument("--dest")
    ap.add_argument("--library", default=str(LIBRARY))
    ap.add_argument("--record", action="store_true")
    a = ap.parse_args(argv)
    lib = json.loads(Path(a.library).read_text(encoding="utf-8"))
    dest = Path(a.dest) if a.dest else ROOT / "assets" / "sfx"
    archives = lib.get("archives", {})
    files = lib["files"]
    if a.only:
        terms = [t.strip() for t in a.only.split(",") if t.strip()]
        files = [f for f in files if any(t in f["id"] or t in f.get("source", "") for t in terms)]

    if a.record:
        n = 0
        for f in files:
            p = safe_target(dest, f["path"])
            if p.is_file():
                f["sha256"], f["bytes"] = sha256_file(p), p.stat().st_size
                n += 1
        Path(a.library).write_text(json.dumps(lib, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print("[fetch_sfx] recorded %d files" % n)
        return 0

    todo, ok = [], 0
    for f in files:
        p = safe_target(dest, f["path"])
        if p.is_file() and p.stat().st_size == f.get("bytes", p.stat().st_size) and sha256_file(p) == f["sha256"]:
            ok += 1
        else:
            todo.append(f)
    print("[fetch_sfx] %d/%d present and verified, %d to fetch" % (ok, len(files), len(todo)))
    if a.check:
        for f in todo:
            print("  missing/bad: %s" % f["path"])
        return 1 if todo else 0

    cache, bad = {}, []
    for f in todo:
        p = safe_target(dest, f["path"])
        try:
            if f.get("archive"):
                arc = archives[f["archive"]]
                if f["archive"] not in cache:
                    print("  archive %s" % f["archive"])
                    cache[f["archive"]] = zipfile.ZipFile(io.BytesIO(download(arc["url"])))
                data = cache[f["archive"]].read(f["member"])          # read only the listed member
            else:
                data = download(f["url"])
                time.sleep(3.0)                                        # be polite to Wikimedia / OpenGameArt
            if hashlib.sha256(data).hexdigest() != f["sha256"]:
                raise IOError("sha256 mismatch")
            p.parent.mkdir(parents=True, exist_ok=True)
            tmp = p.with_name(p.name + ".part")
            tmp.write_bytes(data)
            tmp.replace(p)
            print("  ok   %s" % f["path"])
        except Exception as e:                                         # keep going; sfx.py falls back to synthesis
            bad.append(f["path"])
            print("  FAIL %s (%s)" % (f["path"], e))
    print("[fetch_sfx] done: %d fetched, %d failed" % (len(todo) - len(bad), len(bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
