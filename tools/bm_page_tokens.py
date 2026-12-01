"""Create .env.page4 (Di Belakang Tabir) and .env.page5 (Kita Buat Dia) from a
long-lived USER token, without the token ever being shown on screen.

Run in Terminal from the repo root:
    python3 tools/bm_page_tokens.py
Paste the long-lived user token when asked (input is hidden).
Prints only Page names and IDs. Files are gitignored (.env.*) and chmod 600.
"""
import getpass
import json
import os
import sys
import urllib.parse
import urllib.request

GRAPH = "https://graph.facebook.com/v26.0/"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGETS = {
    "1455488984316806": (".env.page4", "Di Belakang Tabir"),
    "1501607803030816": (".env.page5", "Kita Buat Dia"),
}


def get(path, token, **params):
    params["access_token"] = token
    url = GRAPH + path + "?" + urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            msg = json.load(e).get("error", {}).get("message", "")
        except Exception:
            msg = ""
        sys.exit(f"Graph error {e.code}: {msg[:120]}")


def main():
    user_token = getpass.getpass("Paste long-lived USER token (hidden): ").strip()
    if not user_token:
        sys.exit("No token entered.")
    pages, path, params = {}, "me/accounts", {"fields": "id,name,access_token", "limit": 100}
    while True:
        data = get(path, user_token, **params)
        for p in data.get("data", []):
            pages[p["id"]] = p
        nxt = data.get("paging", {}).get("cursors", {}).get("after")
        if not data.get("paging", {}).get("next") or not nxt:
            break
        params["after"] = nxt
    for pid, (fname, expected) in TARGETS.items():
        p = pages.get(pid)
        if not p:
            print(f"MISSING  {expected} ({pid}): not in this token's Pages. Re-grant it.")
            continue
        check = get("me", p["access_token"], fields="id,name")
        if check.get("id") != pid:
            print(f"MISMATCH {expected}: token resolves to another id. Not written.")
            continue
        dest = os.path.join(ROOT, fname)
        with open(dest, "w") as f:
            f.write(f"FB_PAGE_ID={pid}\nFB_PAGE_TOKEN={p['access_token']}\n")
        os.chmod(dest, 0o600)
        print(f"OK       {check.get('name')} ({pid}) -> {fname}")


if __name__ == "__main__":
    main()
