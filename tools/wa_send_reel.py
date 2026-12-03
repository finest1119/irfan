"""Send a finished, booked reel to Irfan's own WhatsApp (Irfan rule, 3 Dec 2026).

Run on the Mac (the WhatsApp bridge runs there, localhost:8080) right after a reel is
approved AND scheduled on Facebook. No LLM needed: Codex or the chief runs it.

usage: python3 tools/wa_send_reel.py "<FB copy.mp4>" --page ED --when "2026-12-04 01:00" [--title "Pool Pop"] [--cover "<thumb.jpg>"] [--review]

--review: send a finished video for Irfan's approval before booking (Irfan rule, 3 Dec 2026).

The recipient is the WhatsApp account linked to the bridge (Irfan's own number), read at
runtime from the bridge store, so no phone number is kept in this public repo.
"""
import argparse
import json
import os
import sqlite3
import sys
import urllib.request

BRIDGE = "http://localhost:8080/api/send"
STORE = os.path.expanduser("~/Projects/whatsapp-mcp/whatsapp-bridge/store/whatsapp.db")


def own_number():
    with sqlite3.connect(STORE) as db:
        row = db.execute("select jid from whatsmeow_device limit 1").fetchone()
    if not row:
        sys.exit("WhatsApp bridge has no linked device; re-link it on the Mac.")
    return row[0].split("@")[0].split(":")[0]


def send(recipient, message, media=None):
    body = {"recipient": recipient, "message": message}
    if media:
        body["media_path"] = os.path.abspath(media)
    req = urllib.request.Request(BRIDGE, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    try:
        r = json.load(urllib.request.urlopen(req, timeout=300))
    except Exception as e:
        sys.exit(f"WhatsApp bridge not reachable ({type(e).__name__}); is the bridge running on the Mac?")
    if not r.get("success"):
        sys.exit(f"WhatsApp send failed: {r.get('message')}")
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--page", required=True)
    ap.add_argument("--when", required=True, help="scheduled or proposed time, MYT")
    ap.add_argument("--review", action="store_true",
                    help="final video awaiting Irfan's approval (not booked yet)")
    ap.add_argument("--title", default="")
    ap.add_argument("--cover")
    a = ap.parse_args()
    for f in [a.video] + ([a.cover] if a.cover else []):
        if not os.path.exists(f):
            sys.exit(f"file not found: {f}")
    me = own_number()
    title = a.title or os.path.splitext(os.path.basename(a.video))[0]
    if a.review:
        caption = (f"{a.page} · {title}\nUNTUK KELULUSAN (belum ditempah)\n"
                   f"Slot dicadang: {a.when} MYT\nBalas OK untuk tempah, atau bagi komen.")
    else:
        caption = f"{a.page} · {title}\nDijadualkan: {a.when} MYT"
    send(me, caption, a.video)
    if a.cover:
        send(me, "Cover", a.cover)
    print(f"WhatsApp sent: {a.page} {title} ({a.when} MYT)")


if __name__ == "__main__":
    main()
