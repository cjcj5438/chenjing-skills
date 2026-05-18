#!/usr/bin/env python3
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from lib_config import find_workspace, load_audit_config, load_runtime, read_current_run


def main() -> None:
    ws = find_workspace()
    cfg = load_audit_config(ws)
    run_dir = read_current_run(ws, cfg)
    rt = load_runtime(run_dir)

    data = json.loads((run_dir / "traverse_result.json").read_text(encoding="utf-8"))
    visited = data["visited"]
    rows = []
    seen = set()
    for b in data["bugs"]:
        key = (b["path"], b["phenomenon"], b.get("detail", ""))
        if key in seen:
            continue
        seen.add(key)
        rows.append(b)

    lines = [
        f"# {rt.get('projectLabel', 'Admin')} menu traversal bugs",
        "",
        f"- Date: {date.today().isoformat()}",
        f"- Run: `{run_dir.name}`",
        f"- Entry: {rt['entryUrl']}",
        "- Tool: browser-harness",
        f"- Routes visited: {len(visited)}",
        f"- Screenshots: `screenshots/`",
        "",
        "## Blockers",
        "",
    ]
    if data.get("failClicks", 0) > len(visited) * 0.3:
        lines.append(f"- High click failure rate: {data.get('failClicks')} failures; check login or menu state.")
    else:
        lines.append("None recorded for this run (see per-route table).")
    lines.extend(["", "## Bugs", ""])
    for i, b in enumerate(rows, 1):
        lines.append(f"### BUG-{i:03d} [{b['severity']}] {b['path']}")
        lines.append("")
        lines.append(f"- Menu: {b['path']}")
        lines.append(f"- URL: `{b.get('url', '')}`")
        det = b.get("detail", "")
        lines.append(f"- Issue: {b['phenomenon']}" + (f" - {det}" if det else ""))
        lines.append(f"- Repro: {b.get('repro', 'click sidebar menu')}")
        shot = b.get("screenshot", "")
        if shot and not str(shot).startswith("("):
            lines.append(f"- Screenshot: `{shot}`")
        lines.append("")
    lines.extend(["## All routes", "", "| Menu | URL | Status |", "| --- | --- | --- |"])
    for v in visited:
        h = v["health"]
        c = v["click"]
        note = []
        if not c.get("ok"):
            note.append("click-fail")
        if h.get("has404"):
            note.append("404")
        if h.get("empty"):
            note.append("empty")
        if h.get("errors"):
            note.append("toast-error")
        if h.get("consoleLogs"):
            note.append("console")
        status = "OK" if not note else ", ".join(note)
        lines.append(f"| {v['path']} | {h.get('url', '')} | {status} |")

    out = run_dir / "BUGS.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("WROTE", out, "bugs=", len(rows))


if __name__ == "__main__":
    main()
