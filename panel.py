"""Shared panel rendering and usage snapshots. GPL-3.0-only."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def snapshot(used, capacity, source):
    if type(used) is not int or type(capacity) is not int:
        return {"source": source, "used": None, "capacity": None}
    if not 0 <= used <= 2**53 - 1 or not 1 <= capacity <= 2**53 - 1:
        return {"source": source, "used": None, "capacity": None}
    return {"source": source, "used": used, "capacity": capacity}


def codex_snapshot(event, thread_id):
    if not isinstance(event, dict) or event.get("method") != "thread/tokenUsage/updated":
        return None
    params = event.get("params")
    if not isinstance(params, dict) or params.get("threadId") != thread_id:
        return None
    usage = params.get("tokenUsage")
    usage = usage if isinstance(usage, dict) else {}
    last = usage.get("last")
    used = last.get("totalTokens") if isinstance(last, dict) else None
    return snapshot(used, usage.get("modelContextWindow"), "codex-last")


def widget(data=None):
    template = (ROOT / "widget.html").read_text(encoding="utf-8")
    core = (ROOT / "vendor/vial-core.js").read_text(encoding="utf-8")
    return template.replace("/* VIAL_CORE */", core).replace(
        "/* INITIAL */null", json.dumps(data, ensure_ascii=True).replace("<", r"\u003c")
    )
