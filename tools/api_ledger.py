#!/usr/bin/env python3
"""Shared spend ledger for Mac chief tools. Unknown delivery keeps its reservation."""
import fcntl
import json
import math
import os
import uuid
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

LEDGER = Path.home() / "Renders/api-ledger.jsonl"
MYT = ZoneInfo("Asia/Kuala_Lumpur")
LIMIT = 79
# USD / million: input, output, five-minute cache write, one-hour write, hit.
# https://platform.claude.com/docs/en/about-claude/pricing
PRICES = {
    "claude-opus-5-5": (4, 20, 5, 8, .20),
    "claude-sonnet-5-5": (2, 10, 2.5, 4, .10),
    "claude-haiku-5-5": (.10, .50, .125, .20, .01),
    "claude-haiku-5-5-long": (.50, 2.50, .625, 1, .05),
}


def cost(model, inp, out, write=0, hit=0, hour=0, searches=0, batch=False):
    tier = model
    if model == "claude-haiku-5-5" and inp + write + hit > 100000:
        tier += "-long"
    i, o, w, h, r = PRICES[tier]
    tokens = inp*i + out*o + (write-hour)*w + hour*h + hit*r
    return round(tokens / 1e6 * (.5 if batch else 1) + searches*.01, 10)


@contextmanager
def locked():
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    with LEDGER.open("a+", encoding="utf8") as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        stream.seek(0)
        rows = [json.loads(line) for line in stream]
        yield stream, rows


def append(stream, **row):
    row["time"] = datetime.now(MYT).isoformat(timespec="seconds")
    stream.write(json.dumps(row) + "\n")
    stream.flush()
    os.fsync(stream.fileno())


def balances(rows):
    pending = {}
    for row in rows:
        if row.get("event") == "reserve":
            pending[row["id"]] = row["held"]
        elif row.get("event") == "settle":
            pending.pop(row["id"], None)
    return sum(r.get("usd", 0) for r in rows), pending


def reserve(tool, model, amount, ceiling):
    if not math.isfinite(ceiling) or not 0 < amount <= ceiling:
        raise ValueError(f"Request budget exceeded (upper estimate ${amount:.4f}).")
    with locked() as (stream, rows):
        spent, pending = balances(rows)
        if spent + sum(pending.values()) + amount > LIMIT:
            raise ValueError("API ledger limit reached including outstanding reservations.")
        key = uuid.uuid4().hex
        append(stream, event="reserve", id=key, tool=tool, model=model, held=amount)
        return key


def settle(key, usage=None, *, batch=False, status="completed"):
    with locked() as (stream, rows):
        for row in reversed(rows):
            if row.get("id") == key:
                if row["event"] == "settle":
                    return row["usd"]
                break
        else:
            raise ValueError("Unknown ledger reservation")
        def value(field):
            return getattr(usage, field, 0) or 0
        inp, out = value("input_tokens"), value("output_tokens")
        hit, write = value("cache_read_input_tokens"), value("cache_creation_input_tokens")
        hour = getattr(value("cache_creation"), "ephemeral_1h_input_tokens", 0) or 0
        searches = getattr(value("server_tool_use"), "web_search_requests", 0) or 0
        usd = cost(row["model"], inp, out, write, hit, hour, searches, batch)
        append(stream, event="settle", id=key, tool=row["tool"], model=row["model"],
               status=status, input_tokens=inp, output_tokens=out, cache_read_input_tokens=hit,
               cache_creation_input_tokens=write, cache_1h_tokens=hour, searches=searches,
               batch=batch, usd=usd)
        return usd


def bound(request, batch=False):
    # Text bytes conservatively bound token estimates. Each resized image is <= 2000px.
    size = len(json.dumps(request.get("system", ""), ensure_ascii=False).encode()) + 1024
    for msg in request["messages"]:
        for block in msg["content"]:
            size += 8192 if block["type"] == "image" else len(block["text"].encode()) + 64
    search = bool(request.get("tools"))
    if search:
        size += 1000000  # allow a full context of search results for one server tool use
    return cost(request["model"], 0, request["max_tokens"], write=size,
                searches=int(search), batch=batch)


def send(client, tool, request, ceiling):
    import anthropic
    key = reserve(tool, request["model"], bound(request), ceiling)
    try:
        response = client.with_options(max_retries=0).messages.create(**request)
    except anthropic.APIStatusError as exc:
        if 400 <= exc.status_code < 500 and exc.status_code != 408:
            settle(key, status=f"http_{exc.status_code}")
        raise RuntimeError(f"Anthropic HTTP {exc.status_code}") from None
    except Exception as exc:
        raise RuntimeError(f"Delivery unconfirmed ({type(exc).__name__}), hold {key}") from None
    return response, settle(key, response.usage)


def report():
    with locked() as (_, rows):
        total, pending = balances(rows)
        today = datetime.now(MYT).date().isoformat()
        daily = sum(r.get("usd", 0) for r in rows if r["time"].startswith(today))
        print(f"Today MYT ${daily:.8f} | total ${total:.8f} | reserved ${sum(pending.values()):.8f}")


if __name__ == "__main__":
    report()
