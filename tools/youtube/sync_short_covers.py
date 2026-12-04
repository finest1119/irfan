"""Apply the reviewed Shorts cover manifest to existing uploads on one channel."""
import argparse
import csv
import hashlib
import io
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import requests
from PIL import Image, ImageChops, ImageStat

from yt_upload import PAGES, PRIVATE, READY, ROOT, lock, read, save
from youtube_api import API, Uploader, checked


COVERS = READY / "shorts-covers"
MYT = ZoneInfo("Asia/Kuala_Lumpur")


def record(message):
    line = f"- {datetime.now(MYT):%Y-%m-%d %H:%M MYT} | Mac / Shorts covers | {message}"
    with (ROOT / "CODEX-LOG.md").open("a", encoding="utf-8") as stream:
        stream.write(line + "\n")
    print(message, flush=True)


def videos(uploader, ids):
    result = {}
    for start in range(0, len(ids), 50):
        params = {"part": "snippet,status,processingDetails", "id": ",".join(ids[start:start + 50])}
        page = checked(requests.get(API + "videos", headers=uploader.headers, params=params, timeout=30))
        result.update({video["id"]: video for video in page["items"]})
    return result


def cover_distance(video, source):
    thumb = video["snippet"]["thumbnails"].get("shortsAspectRatio")
    if not thumb:
        return None
    response = requests.get(thumb["url"], timeout=25)
    if response.status_code in (403, 404):
        return None
    response.raise_for_status()
    with Image.open(io.BytesIO(response.content)) as delivered:
        if abs(delivered.width / delivered.height - 9 / 16) > 0.01:
            return None
        size = (108, 192)
        a = delivered.convert("RGB").resize(size, Image.Resampling.LANCZOS)
        b = source.resize(size, Image.Resampling.LANCZOS)
        return round(sum(ImageStat.Stat(ImageChops.difference(a, b)).mean) / 3, 2)


def verify_image(video, path):
    with Image.open(path) as image:
        if image.size != (1080, 1920) or image.format != "JPEG":
            raise ValueError(f"Unexpected image dimensions or format: {path.name}")
        return cover_distance(video, image.convert("RGB"))


def sync(page, verify_only=False, uploader=None):
    with (COVERS / "index.csv").open(newline="", encoding="utf-8") as stream:
        rows = [row for row in csv.DictReader(stream) if row["page"] == page]
    if len({row["facebook_id"] for row in rows}) != len(rows):
        raise ValueError("Duplicate reel in cover manifest")
    state_path = COVERS / f"{page}-receipts.json"
    receipts = read(state_path, {})
    held = set(map(str, read(PRIVATE / "hold.json", {}).get(page, [])))
    if uploader is None:
        uploader = Uploader(page, PAGES[page][3])
    ids = {row["facebook_id"]: uploader.state.get(row["facebook_id"], {}).get("youtube_id")
           for row in rows if row["facebook_id"] not in held}
    items = videos(uploader, [vid for vid in ids.values() if vid])
    for row in rows:
        fid = row["facebook_id"]
        vid = ids.get(fid)
        if not vid:
            continue
        if row["youtube_id"] and row["youtube_id"] != vid:
            raise ValueError(f"Upload binding changed for {fid}")
        item = items.get(vid)
        if not item or item["snippet"]["channelId"] != uploader.channel:
            raise ValueError(f"Video ownership not confirmed: {vid}")
        if item.get("processingDetails", {}).get("processingStatus") != "succeeded":
            continue
        status = item["status"]
        if status["privacyStatus"] != "public" and not status.get("publishAt"):
            continue
        path = (COVERS / row["file"]).resolve()
        if path.parent != (COVERS / page).resolve():
            raise ValueError("Cover path must belong to the intended channel")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != row["sha256"]:
            raise ValueError(f"Reviewed cover changed: {path.name}")
        prior = receipts.get(fid, {})
        same = prior.get("youtube_id") == vid and prior.get("sha256") == digest
        if same and prior.get("state") == "verified" and not verify_only:
            continue
        delta = verify_image(item, path)
        receipt = {"youtube_id": vid, "sha256": digest, "layout": row["layout"],
                   "time": datetime.now(timezone.utc).isoformat()}
        if delta is not None and delta <= 3:
            if not same or prior.get("state") != "verified":
                receipts[fid] = dict(receipt, state="verified", pixel_difference=delta)
                save(state_path, receipts)
                record(f"{page} {fid} / {vid} · served portrait cover matches · layout {row['layout']}")
            continue
        if verify_only:
            if same and prior.get("state") == "verified":
                receipts[fid] = dict(receipt, state="needs verification")
                save(state_path, receipts)
            print(f"{page} {vid}: awaiting portrait image match", flush=True)
            continue
        if same and prior.get("state") == "accepted":
            age = datetime.now(timezone.utc) - datetime.fromisoformat(prior["time"])
            if age < timedelta(minutes=30):
                continue
        with path.open("rb") as image:
            response = requests.post("https://www.googleapis.com/upload/youtube/v3/thumbnails/set",
                                     params={"videoId": vid, "uploadType": "media"},
                                     headers={**uploader.headers, "Content-Type": "image/jpeg"},
                                     data=image, timeout=45)
        if not response.ok:
            reasons = [e.get("reason", "") for e in response.json().get("error", {}).get("errors", [])]
            record(f"{page} {fid} / {vid} · cover refused · HTTP {response.status_code} "
                   + ", ".join(reasons))
            return 2
        receipts[fid] = dict(receipt, state="accepted")
        save(state_path, receipts)
        record(f"{page} {fid} / {vid} · YouTube accepted cover · layout {row['layout']}")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--page", required=True, choices=PAGES)
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    with lock("short-covers-" + args.page):
        try:
            result = sync(args.page, args.verify_only)
        except requests.RequestException as exc:
            # Signed CDN URLs and OAuth session details must not reach logs.
            record(f"{args.page} network error ({type(exc).__name__}). Recheck before repeating.")
            result = 1
    raise SystemExit(result)
