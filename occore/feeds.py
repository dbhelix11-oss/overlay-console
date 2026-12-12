"""Normalized feeds: each pipe's lines, converted by a chosen format, appended as JSON Lines to feeds/<pipe>.jsonl for LogWindowViewer.

The pipe stays the only live input (a FIFO read is destructive, so only this app reads it); the feed file is the shareable, replayable copy.
Formats (per pipe, remembered in feeds.json):
  raw   {"ts", "line"}                         every line, untouched         (default)
  json  the line's own JSON object + "ts"       falls back to raw if the line is not a JSON object
  sshd  {"ts","ip","user","result","method"}    sshd "Failed/Accepted ... for USER from IP" lines; other lines are kept as raw
  devlog '#N MM-DD HH:MM:SS LEVEL event  key=value ...' -> seq, logtime, level, event and one field per key=value
  off   nothing is written
A feed is capped at MAX_FEED_BYTES: when full it is renamed to <pipe>.jsonl.1 and a fresh file starts.
"""
import json
import re
import time

from occore.config import ROOT

FEED_DIR = ROOT / "feeds"
SETTINGS_FILE = ROOT / "feeds.json"
DEFAULT_FORMAT = "raw"
MAX_FEED_BYTES = 5 * 1024 * 1024      # past this a feed is rotated: feeds/<pipe>.jsonl -> <pipe>.jsonl.1 (one backup kept, the older one replaced)

_SSHD = re.compile(r"(?P<result>Failed|Accepted) (?P<method>\S+) for (?:invalid user )?(?P<user>\S+) from (?P<ip>[0-9a-fA-F:.]+)")


def fmt_raw(line, ts):
    return {"ts": ts, "line": line}


def fmt_json(line, ts):
    try:
        obj = json.loads(line)
    except ValueError:
        return fmt_raw(line, ts)
    return {"ts": ts, **obj} if isinstance(obj, dict) else fmt_raw(line, ts)


def fmt_sshd(line, ts):
    m = _SSHD.search(line)
    if not m:
        return fmt_raw(line, ts)
    return {"ts": ts, "ip": m["ip"], "user": m["user"], "result": m["result"].lower(), "method": m["method"], "line": line}


_DEVLOG = re.compile(r"^#(?P<seq>\d+)\s+(?P<logtime>\d\d-\d\d \d\d:\d\d:\d\d(?:\.\d+)?)\s+(?P<level>\w+)\s+(?P<rest>.*)$")
_KV = re.compile(r"(?:^|\s{2,})(\w+)=(.*?)(?=\s{2,}\w+=|$)")      # pairs are separated by 2+ spaces; a value may hold single spaces
_RESERVED = {"ts", "line", "seq", "logtime", "level", "event"}


def fmt_devlog(line, ts):
    """'#19  12-11 23:56:51.317 INFO  event text  key=value  key=value' -> {ts, seq, logtime, level, event, <every key=value>, line}."""
    m = _DEVLOG.match(line)
    if not m:
        return fmt_raw(line, ts)
    rest = m["rest"]
    first = re.search(r"\s\s+\w+=", rest)
    event = (rest[:first.start()] if first else rest).strip()
    rec = {"ts": ts, "seq": int(m["seq"]), "logtime": m["logtime"], "level": m["level"], "event": event}
    for k, v in _KV.findall(rest[first.start():] if first else ""):
        rec[k if k not in _RESERVED else f"kv_{k}"] = v
    rec["line"] = line
    return rec


FORMATS = {"raw": fmt_raw, "json": fmt_json, "sshd": fmt_sshd, "devlog": fmt_devlog, "off": None}


class Feeds:
    def __init__(self):
        try:
            data = json.loads(SETTINGS_FILE.read_text())
            saved = data.get("formats", {}) if isinstance(data, dict) else {}
        except (OSError, ValueError):
            saved = {}
        self.formats = {k: v for k, v in saved.items() if v in FORMATS}

    def get(self, pipe):
        return self.formats.get(pipe, DEFAULT_FORMAT)

    def set(self, pipe, fmt):
        if fmt not in FORMATS:
            return
        self.formats[pipe] = fmt
        try:
            SETTINGS_FILE.write_text(json.dumps({"formats": self.formats}, indent=2, sort_keys=True))
        except OSError:
            pass

    def write(self, pipe, line):
        convert = FORMATS[self.get(pipe)]
        if convert is None:
            return
        rec = convert(line, time.time())
        try:
            FEED_DIR.mkdir(parents=True, exist_ok=True)
            path = FEED_DIR / f"{pipe}.jsonl"
            if path.exists() and path.stat().st_size >= MAX_FEED_BYTES:
                path.replace(path.with_name(path.name + ".1"))
            with open(path, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        except OSError:
            pass                      # a full disk must not stop the console showing lines
