"""Shared config for browser-harness admin menu audit."""
from __future__ import annotations

import json
from pathlib import Path

CONFIG_NAME = "browser-harness.audit.json"
CURRENT_RUN_FILE = ".current_run"
SKILL_SCRIPTS_HINT = "python <skill>/scripts/run_audit.py"


def find_workspace(start: Path | None = None) -> Path:
    d = (start or Path.cwd()).resolve()
    for _ in range(16):
        if (d / CONFIG_NAME).is_file():
            return d
        if d.parent == d:
            break
        d = d.parent
    raise SystemExit(
        f"Could not find {CONFIG_NAME}. Run from the target project root, or copy:\n"
        f"  cp <skill>/browser-harness.audit.json.example ./browser-harness.audit.json\n"
        f"Then run: {SKILL_SCRIPTS_HINT}"
    )


def load_audit_config(workspace: Path | None = None) -> dict:
    ws = workspace or find_workspace()
    path = ws / CONFIG_NAME
    with path.open(encoding="utf-8") as f:
        cfg = json.load(f)
    cfg["_workspace"] = str(ws)
    return cfg


def output_base(workspace: Path, cfg: dict) -> Path:
    return workspace / cfg.get("outputBase", "bug-audit")


def read_current_run(workspace: Path, cfg: dict) -> Path:
    p = output_base(workspace, cfg) / CURRENT_RUN_FILE
    if not p.is_file():
        raise SystemExit(f"No active audit run found. Run {SKILL_SCRIPTS_HINT} first.")
    run_dir = Path(p.read_text(encoding="utf-8").strip())
    if not run_dir.is_dir():
        raise SystemExit(f"Audit run directory does not exist: {run_dir}")
    return run_dir


def write_current_run(workspace: Path, cfg: dict, run_dir: Path) -> None:
    base = output_base(workspace, cfg)
    base.mkdir(parents=True, exist_ok=True)
    (base / CURRENT_RUN_FILE).write_text(str(run_dir.resolve()), encoding="utf-8")


def load_runtime(run_dir: Path) -> dict:
    p = run_dir / "audit.runtime.json"
    if not p.is_file():
        raise SystemExit(f"Missing audit.runtime.json: {p}")
    with p.open(encoding="utf-8") as f:
        return json.load(f)


def apply_entry_url_override(cfg: dict, entry_url: str | None) -> dict:
    if entry_url:
        cfg = dict(cfg)
        cfg["entryUrl"] = entry_url.strip()
    return cfg
