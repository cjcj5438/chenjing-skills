---
name: browser-harness-admin-menu-audit
description: Traverse Ant Design admin sidebar menus with browser-harness, capture route-level bugs, and save screenshots. Use when auditing admin menus, backend QA pages, or role-based sidebar routes from a project-local browser-harness.audit.json config.
---

# browser-harness-admin-menu-audit

Audit an already logged-in admin site from the target project root.

## Run

1. Confirm `browser-harness doctor` passes.
2. Ensure `browser-harness.audit.json` exists in the project root.
3. Log in with the intended role in Chrome.
4. Run:

```bash
python <skill>/scripts/run_audit.py
```

Optional flags:

- `--url http://host:port/...`
- `--run-id my-run`
- `--skip-extract`

## Output

- `runs/<id>/menu_routes.json`
- `runs/<id>/traverse_result.json`
- `runs/<id>/screenshots/`
- `runs/<id>/BUGS.md`

## Rules

- Stop if step 1 fails.
- Never reuse stale `menu_routes.json` after extraction fails.
- Click menus by label text, not DOM index.
- Reset captured console logs between route visits.
