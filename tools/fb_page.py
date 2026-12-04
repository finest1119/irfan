"""Book or read back any Page from the Mac via tools/fb_schedule_reel (never prints secrets).
usage:
  .venv/bin/python tools/fb_page.py <wjh|sme|ed|dbt|ajk> check
  .venv/bin/python tools/fb_page.py <page> book <video> <post.md> "YYYY-MM-DD HH:MM" --thumb <jpg>   (time = MYT)
  .venv/bin/python tools/fb_page.py <page> move <video_id> "YYYY-MM-DD HH:MM"
  .venv/bin/python tools/fb_page.py <page> status <video_id>
Deleting is deliberately not supported: deletes need Irfan's explicit yes and are done by hand."""
import os, sys, datetime as dt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools")); os.chdir(ROOT)
from dotenv import dotenv_values
import fb_schedule_reel as F
PAGES = {"wjh": (".env", "1475508022311252", "posting-state-wjh.json"),
         "sme": (".env.page2", "1485761621285655", "page2/output/api-posts.json"),
         "ed": (".env.page3", "1379706781903422", "page3/output/api-posts.json"),
         "dbt": (".env.page4", "1455488984316806", "page4/output/api-posts.json"),
         "ajk": (".env.page5", "1501607803030816", "page5/output/api-posts.json")}
key, cmd, a = sys.argv[1], sys.argv[2], sys.argv[3:]
envf, pid, state = PAGES[key]
e = dotenv_values(os.path.join(ROOT, envf))
F.TOKEN, F.PAGE = e.get("FB_PAGE_TOKEN"), e.get("FB_PAGE_ID")
assert F.PAGE == pid, "env page id does not match " + key
F.STATE = os.path.join(ROOT, state); os.makedirs(os.path.dirname(F.STATE) or ".", exist_ok=True)
MYT = dt.timezone(dt.timedelta(hours=8))
def ts(s): return int(dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=MYT).timestamp())
if cmd == "check":
    me = F.call("GET", "me", fields="id,name"); print("me:", me.get("id"), me.get("name"))
    for path, f in (("scheduled_posts", "id,scheduled_publish_time,message"), ("video_reels", "id,description,created_time")):
        r = F.call("GET", pid + "/" + path, fields=f, limit=50)
        if "ERR" in r: print(path, "read failed"); continue
        print("==", path, len(r.get("data", [])))
        for x in r.get("data", [])[:15]:
            t = x.get("scheduled_publish_time") or x.get("created_time")
            if isinstance(t, int): t = dt.datetime.fromtimestamp(t, MYT).strftime("%d %b %H:%M MYT")
            print(" ", x["id"], t, (x.get("message") or x.get("description") or "")[:50].replace("\n", " "))
elif cmd == "book":
    th = None
    if "--thumb" in a: i = a.index("--thumb"); th = a[i+1]; del a[i:i+2]
    F.main(a[0], a[1], a[2], th)
elif cmd == "move":
    r = F.call("POST", a[0], scheduled_publish_time=ts(a[1])); print("moved" if "ERR" not in r else "move failed")
elif cmd == "status":
    r = F.call("GET", a[0], fields="status,published,scheduled_publish_time"); print({k: v for k, v in r.items() if k != "ERR"} or "read failed")
