#!/usr/bin/env python3
"""Draw i3status items as fossa blocks for i3bar.

Whatever is normal is hidden: volume only shows when muted, VPN only when down.
"""
import json
import os
import subprocess
import sys
from html import escape

BG, CHIP, FG, MUTED = "#0a0f14", "#1a2229", "#d6e4ea", "#8a9ba6"
ATTN, ERROR = "#a78bfa", "#ef4444"
LOW_BATTERY = 15
CORES = os.cpu_count() or 1
EDGE = "\ue0b2"  # powerline left-pointing triangle


def span(text, color, bold=False):
    weight = ' weight="bold"' if bold else ""
    return f'<span foreground="{color}"{weight}>{escape(text)}</span>'


def number(text):
    try:
        return float(text.rstrip("%").replace(",", "."))
    except ValueError:
        return None


def content(name, value):
    """Return the item's markup, or None when there is nothing to say."""
    if not value:
        return None
    if name == "run_watch":
        return span("✗", ERROR) + span(" VPN down", FG) if value == "down" else None
    if name == "volume":
        return span(value, ATTN)
    if name == "disk_info":
        return span("disk ", MUTED) + span(value, FG)
    if name == "memory":
        return span("mem ", MUTED) + span(value, FG)
    if name == "battery":
        n = number(value)
        low = n is not None and n < LOW_BATTERY
        return span("bat ", MUTED) + span(value, ERROR if low else FG)
    if name == "load":
        n = number(value)
        return span("load ", MUTED) + span(value, FG, bold=n is not None and n > CORES)
    return span(value, FG)


def draw(items):
    out = []
    for item in items:
        name, value = item.get("name", ""), item.get("full_text", "").strip()
        base = {"name": name, "markup": "pango", "separator": False}
        if name == "time":
            out.append({**base, "full_text": f" {span(value, FG, bold=True)} ",
                        "separator_block_width": 0})
            continue
        body = content(name, value)
        if body is None:
            continue
        out.append({**base, "name": name + "_edge", "full_text": span(EDGE, CHIP),
                    "separator_block_width": 0})
        out.append({**base, "full_text": f" {body} ", "background": CHIP,
                    "border": CHIP, "border_left": 0, "border_right": 0,
                    "separator_block_width": 6})
    return out


def main():
    env = {**os.environ, "LC_TIME": "C"}  # English day and month names
    proc = subprocess.Popen(["i3status"], stdout=subprocess.PIPE, text=True, env=env)
    try:
        for line in proc.stdout:
            prefix = "," if line.startswith(",") else ""
            body = line[len(prefix):].strip()
            if body.startswith("[{"):
                line = prefix + json.dumps(draw(json.loads(body)), ensure_ascii=False) + "\n"
            sys.stdout.write(line)
            sys.stdout.flush()
    except (BrokenPipeError, KeyboardInterrupt):
        pass
    finally:
        proc.terminate()


if __name__ == "__main__":
    main()
