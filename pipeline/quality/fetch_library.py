"""Quality v5, method 1: download the curated Poly Haven CC0 library listed in pipeline/quality/library.json.

Stdlib only (urllib, hashlib, json, pathlib). Works on Windows and macOS. Files land under
assets/polyhaven/library/{textures,hdris,models}/<id>/ (gitignored). That subtree is deliberately separate from
assets/polyhaven/hdri/ and assets/polyhaven/textures/, which scene_lib_v2.py and cutaway/cutlib.py glob.

library.json is self-contained: every file carries its URL, size and Poly Haven md5, so downloading never calls
the API. The first good download records its sha256 back into library.json; later runs enforce it.

Usage:
  python pipeline/quality/fetch_library.py                    # fetch everything missing/changed
  python pipeline/quality/fetch_library.py --only ID[,ID]     # exact asset ids (e.g. brown_mud_02)
  python pipeline/quality/fetch_library.py --kind texture     # texture | hdri | model (combine with --only)
  python pipeline/quality/fetch_library.py --check            # report only; exit 1 if anything is missing
  python pipeline/quality/fetch_library.py --resolve          # (maintainer) refresh urls/sizes/md5 from api.polyhaven.com
  python pipeline/quality/fetch_library.py --dest DIR         # base folder instead of the repo root (testing)
"""
import argparse
import hashlib
import json
import os
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
LIBRARY = HERE / "library.json"
UA = "Mozilla/5.0 (asset-fetcher/1.0; python urllib)"
API = "https://api.polyhaven.com"
BASE = "assets/polyhaven/library"
SUBDIR = {"texture": "textures", "hdri": "hdris", "model": "models"}
# Poly Haven /files keys -> our map names. 'arm' only when there is no separate roughness map.
TEX_MAPS = (("Diffuse", "diff"), ("nor_gl", "nor_gl"), ("Rough", "rough"), ("Displacement", "disp"),
            ("Metal", "metal"))


# ------------------------------------------------------------------------------------------------ helpers
def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_library():
    return json.loads(LIBRARY.read_text(encoding="utf-8"))


def save_library(lib):
    """Atomic write (temp file + replace) so an interrupted run never leaves half a library.json."""
    fd, tmp = tempfile.mkstemp(prefix="library.", suffix=".json.part", dir=str(HERE))
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(lib, fh, indent=1, ensure_ascii=False)
        fh.write("\n")
    os.replace(tmp, LIBRARY)
    try:
        os.chmod(LIBRARY, 0o644)   # mkstemp creates 0600; keep the committed file world-readable
    except OSError:
        pass


def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def target_of(dest, f):
    return Path(dest).joinpath(*f["path"].split("/"))   # library uses "/" -> native separators here


def file_ok(path, f):
    if not path.exists():
        return False
    if f.get("size") and path.stat().st_size != f["size"]:
        return False
    if f.get("sha256"):
        return sha256(path) == f["sha256"]
    return f.get("md5") is None or md5(path) == f["md5"]


def download(f, target, retries=3):
    """Resumable: a partial <name>.part is continued with an HTTP Range request when the server allows it."""
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_name(target.name + ".part")
    last = None
    for attempt in range(1, retries + 1):
        try:
            have = part.stat().st_size if part.exists() else 0
            if f.get("size") and have > f["size"]:
                part.unlink()
                have = 0
            headers = {"User-Agent": UA}
            if have:
                headers["Range"] = "bytes=%d-" % have
            req = urllib.request.Request(f["url"], headers=headers)
            with urllib.request.urlopen(req, timeout=120) as r:
                mode = "ab" if (have and r.status == 206) else "wb"
                with open(part, mode) as out:
                    while True:
                        b = r.read(1 << 20)
                        if not b:
                            break
                        out.write(b)
            got = part.stat().st_size
            if f.get("size") and got != f["size"]:
                raise IOError("size %d != %d" % (got, f["size"]))
            if f.get("sha256"):
                if sha256(part) != f["sha256"]:
                    part.unlink()
                    raise IOError("sha256 mismatch")
            elif f.get("md5") and md5(part) != f["md5"]:
                part.unlink()
                raise IOError("md5 mismatch")
            os.replace(part, target)
            return
        except Exception as ex:  # network hiccup or bad file -> retry (the .part is kept for resume)
            last = ex
            print("    attempt %d failed: %s" % (attempt, ex))
            time.sleep(2 * attempt)
    raise SystemExit("could not download %s: %s" % (f["url"], last))


# ------------------------------------------------------------------------------------------------ resolve
def _pick(d, res_order, fmt):
    for res in res_order:
        if res in d and fmt in d[res]:
            return res, d[res][fmt]
    return None, None


def _file(url, size, md5_, path):
    return {"url": url, "size": size, "md5": md5_, "sha256": None, "path": path}


def resolve_entry(e):
    """Fill page/real_size_m/files/size for one curated entry from the public Poly Haven API."""
    aid, kind, res = e["id"], e["kind"], e.get("res") or ("1k" if e["kind"] == "model" else "2k")
    info = get_json("%s/info/%s" % (API, aid))
    files = get_json("%s/files/%s" % (API, aid))
    folder = "%s/%s/%s" % (BASE, SUBDIR[kind], aid)
    out = []
    order = (res, "2k", "1k", "4k")
    if kind == "texture":
        for key, name in TEX_MAPS:
            if key not in files:
                continue
            r, j = _pick(files[key], order, "jpg")
            if j:
                out.append(dict(_file(j["url"], j["size"], j["md5"], "%s/%s_%s_%s.jpg" % (folder, aid, name, r)),
                                map=name))
        names = {f["map"] for f in out}
        if "rough" not in names and "arm" in files:
            r, j = _pick(files["arm"], order, "jpg")
            out.append(dict(_file(j["url"], j["size"], j["md5"], "%s/%s_arm_%s.jpg" % (folder, aid, r)), map="arm"))
            names.add("arm")
        missing = {"diff", "nor_gl"} - names
        if missing or not ({"rough", "arm"} & names):
            raise SystemExit("%s: required map(s) missing %s; API keys: %s" % (aid, sorted(missing) or "rough/arm",
                                                                               sorted(files)))
    elif kind == "hdri":
        r, j = _pick(files["hdri"], order, "hdr")
        if not j:
            raise SystemExit("%s: no .hdr; API keys: %s" % (aid, sorted(files["hdri"])))
        out.append(dict(_file(j["url"], j["size"], j["md5"], "%s/%s_%s.hdr" % (folder, aid, r)), map="hdri"))
    elif kind == "model":
        r, g = _pick(files.get("gltf", {}), order, "gltf")
        if not g:
            raise SystemExit("%s: no glTF; API keys: %s" % (aid, sorted(files)))
        out.append(dict(_file(g["url"], g["size"], g["md5"], "%s/%s_%s.gltf" % (folder, aid, r)), map="gltf"))
        for rel, inc in sorted(g.get("include", {}).items()):   # keep include paths exactly as the .gltf names them
            out.append(dict(_file(inc["url"], inc["size"], inc["md5"], "%s/%s" % (folder, rel)), map="include"))
        for key in sorted(files):                              # cut-out alpha maps the glTF does not reference
            if key.endswith("_alpha"):
                ar, j = _pick(files[key], (r,) + order, "jpg")
                if j:
                    out.append(dict(_file(j["url"], j["size"], j["md5"],
                                          "%s/textures/%s_%s_%s.jpg" % (folder, aid, key, ar)), map="alpha"))
        e["res"] = r
    else:
        raise SystemExit("unknown kind %r for %s" % (kind, aid))
    e["res"] = e.get("res") or res
    e["name"] = info.get("name", aid)
    e["page"] = "https://polyhaven.com/a/%s" % aid
    e["license"] = "CC0-1.0"
    e["authors"] = sorted(info.get("authors", {}))
    dims = info.get("dimensions")
    if dims:  # Poly Haven gives millimetres; textures are [w, h], models [x, y, z]
        e["real_size_m"] = [round(v / 1000.0, 3) for v in dims]
    if kind == "hdri" and "evs_cap" in info:
        e["evs_cap"] = info["evs_cap"]
    old = {f["path"]: f.get("sha256") for f in e.get("files", [])}
    for f in out:  # keep sha256 already recorded for an unchanged file
        if old.get(f["path"]) and f["md5"] == next((g.get("md5") for g in e.get("files", []) if g["path"] == f["path"]), None):
            f["sha256"] = old[f["path"]]
    e["files"] = out
    e["size"] = sum(f["size"] for f in out)
    return e


# ------------------------------------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dest", default=str(ROOT), help="base folder the library paths are relative to")
    ap.add_argument("--only", default="", help="comma-separated exact asset ids")
    ap.add_argument("--kind", default="", choices=["", "texture", "hdri", "model"])
    ap.add_argument("--check", action="store_true", help="report only; exit 1 if anything is missing")
    ap.add_argument("--resolve", action="store_true", help="refresh urls/sizes/md5 from the Poly Haven API")
    a = ap.parse_args()

    lib = load_library()
    assets = lib["assets"]
    ids = {x.strip() for x in a.only.split(",") if x.strip()}
    unknown = ids - {e["id"] for e in assets}
    if unknown:
        raise SystemExit("not in library.json: %s" % ", ".join(sorted(unknown)))
    sel = [e for e in assets if (not ids or e["id"] in ids) and (not a.kind or e["kind"] == a.kind)]

    if a.resolve:
        for e in sel:
            resolve_entry(e)
            print("resolved %-8s %-32s %3d files %7.1f MB" % (e["kind"], e["id"], len(e["files"]), e["size"] / 1e6))
            save_library(lib)
        lib["total_size"] = sum(e.get("size", 0) for e in assets)
        save_library(lib)
        print("library total %.1f MB in %d assets" % (lib["total_size"] / 1e6, len(assets)))
        return

    dest = Path(a.dest)
    missing = fetched = 0
    nbytes = 0
    for e in sel:
        if not e.get("files"):
            raise SystemExit("%s has no files; run --resolve first" % e["id"])
        for f in e["files"]:
            t = target_of(dest, f)
            if t.exists() and f.get("sha256") and t.stat().st_size == f["size"]:
                # fast path: size matches and sha256 is on record -> verify only on --check
                if not a.check or sha256(t) == f["sha256"]:
                    nbytes += f["size"]
                    continue
            elif file_ok(t, f):
                if not f.get("sha256"):
                    f["sha256"] = sha256(t)
                    save_library(lib)
                nbytes += f["size"]
                continue
            state = "changed " if t.exists() else "missing "
            if a.check:
                print("%s%s  %s" % (state, e["id"], f["path"]))
                missing += 1
                continue
            print("%s%-28s %s (%.1f MB)" % (state, e["id"], Path(f["path"]).name, f["size"] / 1e6))
            download(f, t)
            f["sha256"] = sha256(t)
            save_library(lib)  # record progress after every file (resume-safe)
            fetched += 1
            nbytes += f["size"]
    print("%s: %d assets, %d files fetched, %d missing, %.1f MB on disk for the selection"
          % ("check" if a.check else "fetch", len(sel), fetched, missing, nbytes / 1e6))
    if a.check and missing:
        sys.exit(1)


if __name__ == "__main__":
    main()
