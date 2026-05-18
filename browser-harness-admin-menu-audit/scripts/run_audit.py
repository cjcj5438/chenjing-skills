#!/usr/bin/env python3
"""Orchestrate admin menu bug audit with browser-harness."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from lib_config import (
    apply_entry_url_override,
    find_workspace,
    load_audit_config,
    output_base,
    write_current_run,
)

ROOT = Path(__file__).resolve().parent


def materialize_bh_script(source: Path, run_dir: Path, runtime: dict) -> Path:
    header = f'RUN_DIR = r"{run_dir}"\nRUNTIME = {json.dumps(runtime, ensure_ascii=False)}\n\n'
    out = run_dir / f"_bh_{source.name}"
    out.write_text(header + source.read_text(encoding="utf-8"), encoding="utf-8")
    return out


def run_browser_harness(script: Path) -> None:
    print(">>", script.name)
    if sys.platform == "win32":
        cmd = [
            "powershell",
            "-NoProfile",
            "-Command",
            (
                "[Console]::InputEncoding = [System.Text.UTF8Encoding]::new($false); "
                "[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false); "
                f"Get-Content -LiteralPath '{script}' -Encoding UTF8 -Raw | browser-harness"
            ),
        ]
        r = subprocess.run(cmd, cwd=str(script.parent))
    else:
        content = script.read_text(encoding="utf-8")
        r = subprocess.run(["browser-harness"], input=content, text=True, cwd=str(script.parent))
    if r.returncode != 0:
        raise SystemExit(f"browser-harness step failed: {script.name} (exit {r.returncode})")


def main() -> None:
    parser = argparse.ArgumentParser(description="Admin menu bug audit (browser-harness)")
    parser.add_argument("--url", help="Override entryUrl in browser-harness.audit.json")
    parser.add_argument("--run-id", help="Custom run folder name (default YYYYMMDD-HHMMSS)")
    parser.add_argument("--skip-extract", action="store_true")
    args = parser.parse_args()

    workspace = find_workspace()
    cfg = apply_entry_url_override(load_audit_config(workspace), args.url)

    run_name = args.run_id or datetime.now().strftime("%Y%m%d-%H%M%S")
    run_dir = output_base(workspace, cfg) / "runs" / run_name
    shots = run_dir / "screenshots"
    shots.mkdir(parents=True, exist_ok=True)

    runtime = {
        "workspace": str(workspace),
        "projectLabel": cfg.get("projectLabel", "admin"),
        "entryUrl": cfg["entryUrl"],
        "runDir": str(run_dir),
        "screenshotDir": str(shots),
        "menuRootSelector": cfg.get("menuRootSelector", ".ant-menu-root"),
        "waitMenuSeconds": int(cfg.get("waitMenuSeconds", 30)),
        "minRoutes": int(cfg.get("minRoutes", 1)),
        "startedAt": datetime.now().isoformat(timespec="seconds"),
    }
    (run_dir / "audit.runtime.json").write_text(
        json.dumps(runtime, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    write_current_run(workspace, cfg, run_dir)
    print("RUN_DIR", run_dir)

    doctor = subprocess.run(["browser-harness", "doctor"])
    if doctor.returncode != 0:
        raise SystemExit("browser-harness doctor failed. Fix Chrome or daemon first.")

    if not args.skip_extract:
        run_browser_harness(materialize_bh_script(ROOT / "extract_menu_routes.py", run_dir, runtime))
        menu_path = run_dir / "menu_routes.json"
        if not menu_path.is_file():
            raise SystemExit("Step 1 failed: menu_routes.json missing.")
        routes = json.loads(menu_path.read_text(encoding="utf-8"))
        if len(routes) < runtime["minRoutes"]:
            raise SystemExit(
                f"Too few routes ({len(routes)} < {runtime['minRoutes']}). "
                "Check login, menu render, or increase waitMenuSeconds."
            )

    run_browser_harness(materialize_bh_script(ROOT / "traverse_menus.py", run_dir, runtime))

    traverse_path = run_dir / "traverse_result.json"
    if not traverse_path.is_file():
        raise SystemExit("Step 2 failed: traverse_result.json missing.")

    tr = json.loads(traverse_path.read_text(encoding="utf-8"))
    visited_n = len(tr.get("visited", []))
    menu_n = len(json.loads((run_dir / "menu_routes.json").read_text(encoding="utf-8")))
    if visited_n != menu_n:
        print(f"WARN: visited({visited_n}) != menu_routes({menu_n})", file=sys.stderr)

    subprocess.run([sys.executable, str(ROOT / "gen_bugs_md.py")], cwd=str(ROOT), check=True)
    print("DONE", run_dir / "BUGS.md")


if __name__ == "__main__":
    main()
