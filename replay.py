"""Read one thread's app-server notifications from stdin and export a local vial."""
import argparse
import json
import sys
from pathlib import Path

from panel import codex_snapshot, snapshot, widget


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--thread", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    latest = snapshot(None, None, "codex-last")
    for number, line in enumerate(sys.stdin, 1):
        if line.strip():
            try:
                event = json.loads(line)
            except ValueError:
                parser.error(f"输入第 {number} 行不是 JSON")
            update = codex_snapshot(event, args.thread)
            if update is not None:
                latest = update
    with args.output.open("x", encoding="utf-8") as output:
        output.write(widget(latest))


if __name__ == "__main__":
    main()
