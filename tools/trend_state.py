#!/usr/bin/env python3
"""Keep the trend history out of the agent context.

The history in state/seen_items.json grows with every /trends run, while a
command only ever needs a handful of entries. These subcommands are the only
way the workflow reads or writes it:

  store   --in FILE [--dry-run]   upsert source items; prints new and updated keys
  list    [--status S] [--source S] [--limit N]
                                  compact rows ordered by score, then momentum
  get     REF                     one entry; REF is a key or a URL
  scores  --in FILE               apply /rank's scores (JSON array of {key, score, notes})
  status  REF STATUS              set an entry's status

An item from a source skill is a JSON object with at least `title` and `url`,
plus optional `source`, `author`, `description`, `date` and `metrics`
(`stars`, `stars_today`, `forks`, `language`, `reactions`). Items are keyed:

  github:   gh:<owner>/<repo>, lowercased
  linkedin: li:<post URL without query or trailing slash>
  other:    url:<URL without query or trailing slash>

Text fields are third-party data. This tool stores them; it never acts on them.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "state" / "seen_items.json"
STATUSES = ("new", "ranked", "skipped", "digested", "scripted")
GITHUB_PATH = re.compile(r"^/([A-Za-z0-9-]+)/([A-Za-z0-9._-]+?)(?:\.git)?/?$")
TEXT_FIELDS = ("title", "author", "description", "date")
TEXT_MAX = 500


def _utf8_output() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure:
            reconfigure(encoding="utf-8")


def today() -> str:
    return date.today().isoformat()


def norm_url(url: str) -> str:
    parts = urlsplit(url.strip())
    if parts.scheme not in ("http", "https") or not parts.netloc:
        raise ValueError(f"not an http(s) URL: {url!r}")
    host = parts.netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    return urlunsplit(("https", host, parts.path.rstrip("/"), "", ""))


def make_key(item: dict) -> str:
    url = norm_url(item["url"])
    parts = urlsplit(url)
    if parts.netloc == "github.com":
        match = GITHUB_PATH.match(parts.path)
        if match:
            return f"gh:{match.group(1)}/{match.group(2)}".lower()
    if parts.netloc.endswith("linkedin.com"):
        return f"li:{url}"
    return f"url:{url}"


def source_of(key: str) -> str:
    return {"gh": "github", "li": "linkedin"}.get(key.split(":", 1)[0], "web")


def load_state(path: Path = STATE) -> dict:
    if not path.exists():
        return {"items": {}}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("items"), dict):
        raise ValueError(f"{path} is not a trend history (expected an object with 'items')")
    return data


def save_state(data: dict, path: Path = STATE) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".seen_items.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2, sort_keys=True)
            handle.write("\n")
        os.replace(tmp, path)
    finally:
        Path(tmp).unlink(missing_ok=True)


def _clip(value):
    if not isinstance(value, str):
        return value
    value = " ".join(value.split())
    return value if len(value) <= TEXT_MAX else value[: TEXT_MAX - 1] + "…"


def _metrics(raw) -> dict:
    if not isinstance(raw, dict):
        return {}
    out = {}
    for name in ("stars", "stars_today", "stars_period", "forks", "reactions", "comments"):
        value = raw.get(name)
        if isinstance(value, (int, float)) and not isinstance(value, bool) and value >= 0:
            out[name] = int(value)
    for name in ("language", "period"):
        if isinstance(raw.get(name), str):
            out[name] = _clip(raw[name])
    return out


def momentum(entry: dict) -> float:
    """Stars gained per day: the source's own figure, else the delta between runs."""
    metrics = entry.get("metrics", {})
    if "stars_today" in metrics:
        return float(metrics["stars_today"])
    history = entry.get("history", [])
    if len(history) >= 2:
        first, last = history[0], history[-1]
        days = (date.fromisoformat(last["date"]) - date.fromisoformat(first["date"])).days
        if days > 0:
            return round((last["stars"] - first["stars"]) / days, 1)
    if "stars_period" in metrics:
        days = {"daily": 1, "weekly": 7, "monthly": 30}.get(metrics.get("period", ""), 1)
        return round(metrics["stars_period"] / days, 1)
    reactions = metrics.get("reactions")
    return float(reactions) if reactions is not None else 0.0


def read_items(path: Path) -> list:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read {path}: {exc}") from exc
    if isinstance(data, dict):
        data = data.get("items")
    if not isinstance(data, list):
        raise ValueError("input must be a JSON array of items")
    return data


def store(data: dict, items: list, when: str) -> dict:
    added, updated, rejected = [], [], []
    store_items = data["items"]
    for item in items:
        try:
            if not isinstance(item, dict) or not str(item.get("title", "")).strip():
                raise ValueError("item needs a non-empty title")
            key = make_key(item)
        except (KeyError, TypeError, ValueError) as exc:
            rejected.append({"item": str(item)[:120], "reason": str(exc)})
            continue
        metrics = _metrics(item.get("metrics"))
        entry = store_items.get(key)
        if entry is None:
            entry = {
                "key": key,
                "source": item.get("source") if isinstance(item.get("source"), str) else source_of(key),
                "url": norm_url(item["url"]),
                "first_seen": when,
                "status": "new",
                "history": [],
            }
            store_items[key] = entry
            added.append(key)
        elif key not in added and key not in updated:
            updated.append(key)
        for field in TEXT_FIELDS:
            if isinstance(item.get(field), str) and item[field].strip():
                entry[field] = _clip(item[field])
        entry["metrics"] = {**entry.get("metrics", {}), **metrics}
        entry["last_seen"] = when
        if "stars" in metrics:
            history = entry.setdefault("history", [])
            if history and history[-1]["date"] == when:
                history[-1]["stars"] = metrics["stars"]
            else:
                history.append({"date": when, "stars": metrics["stars"]})
            del history[:-30]
    return {"added": added, "updated": updated, "rejected": rejected}


def ordered(data: dict, status=None, source=None) -> list:
    rows = [e for e in data["items"].values()
            if (status is None or e.get("status") == status) and (source is None or e.get("source") == source)]
    rows.sort(key=lambda e: (-(e.get("score") or 0), -momentum(e), e.get("first_seen", ""), e["key"]))
    return rows


def compact(entry: dict, position: int) -> dict:
    row = {"n": position, "key": entry["key"], "title": entry.get("title"), "url": entry["url"],
           "source": entry.get("source"), "status": entry.get("status"), "momentum": momentum(entry)}
    for field in ("description", "score", "notes", "date"):
        if entry.get(field) not in (None, ""):
            row[field] = entry[field]
    stars = entry.get("metrics", {}).get("stars")
    if stars is not None:
        row["stars"] = stars
    return row


def resolve(data: dict, ref: str) -> dict:
    if ref in data["items"]:
        return data["items"][ref]
    try:
        key = make_key({"url": ref})
    except ValueError:
        key = ref.lower()
    if key in data["items"]:
        return data["items"][key]
    raise KeyError(f"no entry for {ref!r}")


def apply_scores(data: dict, scores: list) -> dict:
    applied, missing = [], []
    for row in scores:
        if not isinstance(row, dict) or row.get("key") not in data["items"]:
            missing.append(row.get("key") if isinstance(row, dict) else str(row)[:80])
            continue
        entry = data["items"][row["key"]]
        score = row.get("score")
        if not isinstance(score, (int, float)) or isinstance(score, bool) or not 0 <= score <= 100:
            missing.append(row["key"])
            continue
        entry["score"] = round(float(score), 1)
        if isinstance(row.get("notes"), str):
            entry["notes"] = _clip(row["notes"])
        entry["status"] = "skipped" if row.get("skip") is True else "ranked"
        entry["ranked_on"] = today()
        applied.append(row["key"])
    return {"applied": applied, "rejected": missing}


def main(argv=None) -> int:
    _utf8_output()
    parser = argparse.ArgumentParser(prog="trend_state.py", description=__doc__.split("\n\n")[0])
    parser.add_argument("--state", type=Path, default=STATE, help=argparse.SUPPRESS)
    sub = parser.add_subparsers(dest="command", required=True)
    p_store = sub.add_parser("store")
    p_store.add_argument("--in", dest="infile", type=Path, required=True)
    p_store.add_argument("--dry-run", action="store_true")
    p_store.add_argument("--date", default=None, help=argparse.SUPPRESS)
    p_list = sub.add_parser("list")
    p_list.add_argument("--status", choices=STATUSES)
    p_list.add_argument("--source", choices=("github", "linkedin", "web"))
    p_list.add_argument("--limit", type=int, default=20)
    p_get = sub.add_parser("get")
    p_get.add_argument("ref")
    p_scores = sub.add_parser("scores")
    p_scores.add_argument("--in", dest="infile", type=Path, required=True)
    p_status = sub.add_parser("status")
    p_status.add_argument("ref")
    p_status.add_argument("status", choices=STATUSES)
    args = parser.parse_args(argv)

    try:
        data = load_state(args.state)
        if args.command == "store":
            result = store(data, read_items(args.infile), args.date or today())
            if not args.dry_run:
                save_state(data, args.state)
            result["dry_run"] = args.dry_run
            result["new"] = [compact(data["items"][k], i + 1) for i, k in enumerate(result["added"])]
            print(json.dumps(result, ensure_ascii=False, indent=2))
        elif args.command == "list":
            rows = ordered(data, args.status, args.source)
            total = len(rows)
            print(json.dumps({"total": total, "items": [compact(e, i + 1) for i, e in enumerate(rows[: args.limit])]},
                             ensure_ascii=False, indent=2))
        elif args.command == "get":
            print(json.dumps(resolve(data, args.ref), ensure_ascii=False, indent=2))
        elif args.command == "scores":
            result = apply_scores(data, read_items(args.infile))
            save_state(data, args.state)
            print(json.dumps(result, ensure_ascii=False, indent=2))
        elif args.command == "status":
            entry = resolve(data, args.ref)
            entry["status"] = args.status
            entry["status_changed"] = today()
            save_state(data, args.state)
            print(json.dumps({"key": entry["key"], "status": args.status}))
    except (ValueError, KeyError, OSError) as exc:
        print(f"trend_state: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
