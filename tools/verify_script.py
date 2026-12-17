#!/usr/bin/env python3
"""Check a /video package deterministically, and build its subtitles.

  check DIR [--wps 4.0] [--min 60] [--max 90] [--line-chars 32] [--lines 2]
      Prints a pass/fail checklist for DIR/{summary,script,storyboard,post}.md
      and exits 1 if any check fails.
  srt DIR [--chars 42]
      Writes DIR/captions.srt from the script's segment timings.

script.md holds one segment per line, in order:

    [00:00-00:03] HOOK: narration ...
    [00:03-00:15] WHAT: narration ...
    [01:05-01:15] CTA: narration ...

Narration speed is counted in space-separated words; for Vietnamese a word is
one syllable, and about 4 per second is a natural short-video pace (`--wps`).
A segment may run up to 25% faster than that before it is flagged, and the
narration must fill at least 70% of the runtime (short videos have no dead air).

Number grounding: every number of 11 or more (and any number carrying a unit
such as k, %, x, triệu, nghìn) in the narration and on-screen text must match a
number in summary.md, within 5% so that "gần 11 nghìn" can stand for 10,936.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

SEGMENT = re.compile(r"^\[(\d{1,2}):(\d{2})-(\d{1,2}):(\d{2})\]\s*([A-ZĐ][A-ZĐ0-9 _-]*):\s*(.+)$")
NUMBER = re.compile(
    r"(?<![\w.,])(\d+(?:[.,]\d+)*)\s*(k|K|M|B|%|x|lần|nghìn|ngàn|triệu|tỷ|tỉ)?(?![\w])", re.UNICODE)
SCALE = {"k": 1e3, "K": 1e3, "nghìn": 1e3, "ngàn": 1e3, "M": 1e6, "triệu": 1e6, "B": 1e9, "tỷ": 1e9, "tỉ": 1e9}
URL = re.compile(r"https?://\S+")
HASHTAG = re.compile(r"(?<!\w)#[\w]+", re.UNICODE)
TOLERANCE = 0.05
FILL = 0.7


def _utf8_output() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure:
            reconfigure(encoding="utf-8")


def parse_script(text: str) -> list:
    segments = []
    for line in text.splitlines():
        match = SEGMENT.match(line.strip())
        if match:
            m1, s1, m2, s2, label, narration = match.groups()
            segments.append({"start": int(m1) * 60 + int(s1), "end": int(m2) * 60 + int(s2),
                             "label": label.strip(), "text": narration.strip()})
    return segments


def parse_storyboard(text: str) -> list:
    rows = []
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 4 or not re.match(r"^\d{1,2}:\d{2}-\d{1,2}:\d{2}$", cells[1]):
            continue
        rows.append({"time": cells[1], "onscreen": cells[2], "visual": cells[3]})
    return rows


def section(text: str, heading: str) -> str:
    match = re.search(rf"^##\s+{re.escape(heading)}\s*$(.*?)(?=^##\s|\Z)", text, re.M | re.S | re.I)
    return match.group(1).strip() if match else ""


def number_value(digits: str, unit) -> float:
    groups = re.split(r"[.,]", digits)
    if len(groups) > 1 and all(len(g) == 3 for g in groups[1:]):
        value = float("".join(groups))  # thousands separators, either style
    else:
        value = float(digits.replace(",", "."))
    return value * SCALE.get(unit or "", 1)


def numbers(text: str, all_numbers: bool = False) -> list:
    found = []
    for match in NUMBER.finditer(URL.sub(" ", text)):
        digits, unit = match.group(1), match.group(2)
        try:
            value = number_value(digits, unit)
        except ValueError:
            continue
        if all_numbers or unit or value >= 11:
            found.append((match.group(0).strip(), value))
    return found


def grounded(value: float, known: list) -> bool:
    return any(abs(value - k) <= TOLERANCE * max(abs(k), 1) for k in known)


def fmt(seconds: float) -> str:
    return f"{int(seconds // 60):02d}:{int(seconds % 60):02d}"


def check(folder: Path, wps: float, min_s: int, max_s: int, line_chars: int, max_lines: int) -> list:
    results = []

    def add(ok: bool, name: str, detail: str = "") -> None:
        results.append((ok, name, detail))

    files = {name: folder / f"{name}.md" for name in ("summary", "script", "storyboard", "post")}
    missing = [f"{n}.md" for n, p in files.items() if not p.is_file()]
    add(not missing, "all package files present", ", ".join(missing))
    if missing:
        return results
    summary, script, board, post = (files[n].read_text(encoding="utf-8") for n in ("summary", "script", "storyboard", "post"))

    sources = URL.findall(section(summary, "Sources") or section(summary, "Nguồn"))
    add(bool(sources), "summary.md lists sources under '## Sources'", f"{len(sources)} URL(s)")

    segments = parse_script(script)
    add(len(segments) >= 3, "script has at least 3 timed segments", f"{len(segments)} found")
    if not segments:
        return results

    first, last = segments[0], segments[-1]
    add(first["label"] == "HOOK" and first["start"] == 0 and first["end"] <= 3,
        "hook opens the video and ends by 0:03", f"{first['label']} {fmt(first['start'])}-{fmt(first['end'])}")
    add(last["label"] == "CTA", "last segment is the CTA", last["label"])

    gaps = [f"{fmt(a['end'])}≠{fmt(b['start'])}" for a, b in zip(segments, segments[1:]) if a["end"] != b["start"]]
    backwards = [fmt(s["start"]) for s in segments if s["end"] <= s["start"]]
    add(not gaps and not backwards, "segments are contiguous and move forward", ", ".join(gaps + backwards))

    total = last["end"]
    add(min_s <= total <= max_s, f"runtime between {min_s}s and {max_s}s", f"{total}s")

    words = sum(len(s["text"].split()) for s in segments)
    spoken = words / wps
    add(spoken <= total, "narration fits the runtime", f"{words} words ≈ {spoken:.0f}s at {wps} words/s, runtime {total}s")
    add(spoken >= FILL * total, f"narration fills at least {FILL:.0%} of the runtime", f"≈ {spoken / total:.0%}")
    rushed = [f"{fmt(s['start'])} {len(s['text'].split()) / (s['end'] - s['start']):.1f} w/s"
              for s in segments if s["end"] > s["start"] and len(s["text"].split()) / (s["end"] - s["start"]) > wps * 1.25]
    add(not rushed, f"no segment faster than {wps * 1.25:.2f} words/s", "; ".join(rushed))

    rows = parse_storyboard(board)
    script_times = [f"{fmt(s['start'])}-{fmt(s['end'])}" for s in segments]
    board_times = [r["time"] for r in rows]
    add(board_times == script_times, "storyboard has one row per script segment with matching times",
        "" if board_times == script_times else f"script {script_times} vs storyboard {board_times}")

    long_lines = []
    for row in rows:
        lines = [l.strip() for l in re.split(r"<br\s*/?>", row["onscreen"]) if l.strip() and l.strip() != "—"]
        if len(lines) > max_lines or any(len(l) > line_chars for l in lines):
            long_lines.append(f"{row['time']}: {row['onscreen'][:60]}")
    add(not long_lines, f"on-screen text ≤ {max_lines} lines of ≤ {line_chars} chars", "; ".join(long_lines))
    empty_visual = [r["time"] for r in rows if not r["visual"] or r["visual"] == "—"]
    add(not empty_visual, "every storyboard row names a visual", ", ".join(empty_visual))

    known = [v for _, v in numbers(summary, all_numbers=True)]
    claimed = numbers(" ".join(s["text"] for s in segments) + " " + " ".join(r["onscreen"] for r in rows))
    ungrounded = sorted({raw for raw, value in claimed if not grounded(value, known)})
    add(not ungrounded, "every number in script and on-screen text appears in summary.md", ", ".join(ungrounded))

    caption = section(post, "Caption")
    tags = HASHTAG.findall(section(post, "Hashtags"))
    add(0 < len(caption) <= 2200, "caption present and ≤ 2200 characters", f"{len(caption)} chars")
    add(3 <= len(tags) <= 8, "3 to 8 hashtags", f"{len(tags)}")
    post_numbers = sorted({raw for raw, value in numbers(caption + " " + section(post, "Pinned comment"))
                           if not grounded(value, known)})
    add(not post_numbers, "numbers in post.md appear in summary.md", ", ".join(post_numbers))
    return results


def srt_time(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def chunks(text: str, limit: int) -> list:
    out, current = [], ""
    for word in text.split():
        candidate = f"{current} {word}".strip()
        if current and len(candidate) > limit:
            out.append(current)
            current = word
        else:
            current = candidate
    if current:
        out.append(current)
    return out


def build_srt(segments: list, limit: int) -> str:
    cues, index = [], 1
    for seg in segments:
        parts = chunks(seg["text"], limit)
        total_chars = sum(len(p) for p in parts) or 1
        start = float(seg["start"])
        span = seg["end"] - seg["start"]
        for part in parts:
            end = start + span * len(part) / total_chars
            cues.append(f"{index}\n{srt_time(start)} --> {srt_time(end)}\n{part}\n")
            index, start = index + 1, end
    return "\n".join(cues)


def main(argv=None) -> int:
    _utf8_output()
    parser = argparse.ArgumentParser(prog="verify_script.py", description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p_check = sub.add_parser("check")
    p_check.add_argument("folder", type=Path)
    p_check.add_argument("--wps", type=float, default=4.0)
    p_check.add_argument("--min", dest="min_s", type=int, default=60)
    p_check.add_argument("--max", dest="max_s", type=int, default=90)
    p_check.add_argument("--line-chars", type=int, default=32)
    p_check.add_argument("--lines", type=int, default=2)
    p_srt = sub.add_parser("srt")
    p_srt.add_argument("folder", type=Path)
    p_srt.add_argument("--chars", type=int, default=42)
    args = parser.parse_args(argv)

    if not args.folder.is_dir():
        print(f"verify_script: {args.folder} is not a folder", file=sys.stderr)
        return 2
    if args.command == "srt":
        script = args.folder / "script.md"
        if not script.is_file():
            print(f"verify_script: {script} not found", file=sys.stderr)
            return 2
        segments = parse_script(script.read_text(encoding="utf-8"))
        if not segments:
            print("verify_script: no timed segments in script.md", file=sys.stderr)
            return 1
        out = args.folder / "captions.srt"
        out.write_text(build_srt(segments, args.chars), encoding="utf-8")
        print(f"saved={out} cues={build_srt(segments, args.chars).count(' --> ')}")
        return 0

    results = check(args.folder, args.wps, args.min_s, args.max_s, args.line_chars, args.lines)
    for ok, name, detail in results:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))
    failed = sum(1 for ok, _, _ in results if not ok)
    print(f"--- {len(results) - failed}/{len(results)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
