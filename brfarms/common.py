"""Shared helpers: paths, JSON/YAML loading, logging, time zone."""
from __future__ import annotations

import json
import logging
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
ET = ZoneInfo("America/New_York")

log = logging.getLogger("brfarms")
if not log.handlers:
    _h = logging.StreamHandler()
    _h.setFormatter(logging.Formatter("[%(asctime)s] %(levelname)s %(message)s", "%H:%M:%S"))
    log.addHandler(_h)
    log.setLevel(os.getenv("BRFARMS_LOG_LEVEL", "INFO"))


def now_et() -> datetime:
    return datetime.now(ET)


def read_json(path: str | Path, default: Any = None) -> Any:
    p = Path(path)
    if not p.exists():
        return default
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def write_json(path: str | Path, data: Any) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    return p


def _scalar(v: str) -> Any:
    v = v.strip()
    if v == "" or v in ("null", "~"):
        return None
    if v.startswith("[") and v.endswith("]"):
        inner = v[1:-1].strip()
        return [_scalar(x) for x in _split_commas(inner)] if inner else []
    if v.startswith("{") and v.endswith("}"):
        inner = v[1:-1].strip()
        out = {}
        for part in _split_commas(inner):
            k, _, val = part.partition(":")
            out[k.strip().strip("'\"")] = _scalar(val)
        return out
    if (v[0] == v[-1]) and v[0] in "'\"" and len(v) >= 2:
        return v[1:-1]
    if v.lower() in ("true", "yes"):
        return True
    if v.lower() in ("false", "no"):
        return False
    if re.fullmatch(r"-?\d+", v):
        return int(v)
    if re.fullmatch(r"-?\d+\.\d+", v):
        return float(v)
    return v


def _split_commas(s: str) -> list[str]:
    parts, buf, quote = [], "", None
    for ch in s:
        if quote:
            buf += ch
            if ch == quote:
                quote = None
        elif ch in "'\"":
            quote = ch
            buf += ch
        elif ch == ",":
            parts.append(buf)
            buf = ""
        else:
            buf += ch
    if buf.strip():
        parts.append(buf)
    return parts


def _mini_yaml(text: str) -> Any:
    """Tiny YAML subset parser (maps, lists, inline lists, scalars, comments).

    Used only when PyYAML is not installed. Enough for config/*.yaml in this repo.
    """
    lines = []
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        # strip trailing comments that are not inside quotes
        line = re.sub(r"\s+#.*$", "", raw.rstrip())
        indent = len(line) - len(line.lstrip(" "))
        lines.append((indent, line.strip()))

    def parse_block(i: int, indent: int):
        if i >= len(lines):
            return None, i
        if lines[i][1].startswith("- "):
            items = []
            while i < len(lines) and lines[i][0] == indent and lines[i][1].startswith("- "):
                body = lines[i][1][2:].strip()
                if ":" in body and not body.startswith(("[", "{", "'", '\"')):
                    # list of maps: inline first key, then deeper keys
                    sub = [(indent + 2, body)]
                    j = i + 1
                    while j < len(lines) and lines[j][0] > indent:
                        sub.append(lines[j])
                        j += 1
                    val, _ = _parse_lines(sub, indent + 2)
                    items.append(val)
                    i = j
                elif body == "":
                    val, i = parse_block(i + 1, lines[i + 1][0] if i + 1 < len(lines) else indent)
                    items.append(val)
                else:
                    items.append(_scalar(body))
                    i += 1
            return items, i
        return _parse_map(i, indent)

    def _parse_map(i: int, indent: int):
        out: dict[str, Any] = {}
        while i < len(lines) and lines[i][0] == indent and not lines[i][1].startswith("- "):
            key, _, rest = lines[i][1].partition(":")
            key = key.strip().strip("'\"")
            rest = rest.strip()
            if rest:
                out[key] = _scalar(rest)
                i += 1
            else:
                if i + 1 < len(lines) and (lines[i + 1][0] > indent or
                                           (lines[i + 1][0] == indent and lines[i + 1][1].startswith("- "))):
                    nxt_indent = lines[i + 1][0]
                    out[key], i = parse_block(i + 1, nxt_indent)
                else:
                    out[key] = None
                    i += 1
        return out, i

    def _parse_lines(sub, indent):
        nonlocal lines
        saved = lines
        lines = sub
        try:
            return parse_block(0, indent)
        finally:
            lines = saved

    val, _ = parse_block(0, lines[0][0] if lines else 0)
    return val


def load_yaml(path: str | Path) -> Any:
    text = Path(path).read_text(encoding="utf-8")
    try:
        import yaml  # type: ignore

        return yaml.safe_load(text)
    except ImportError:
        return _mini_yaml(text)


def slugify(s: str, max_len: int = 60) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", s.lower()).strip("-")
    return s[:max_len] or "untitled"


def load_env(path: str | Path = ROOT / ".env") -> None:
    """Load KEY=VALUE lines from .env without overriding existing env vars."""
    p = Path(path)
    if not p.exists():
        return
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        os.environ.setdefault(k.strip(), v.strip().strip("'\""))
