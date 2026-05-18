# Step 1: extract sidebar menu -> menu_routes.json (Ant Design .ant-menu-root)
# RUN_DIR / RUNTIME injected by run_audit.py into run_dir/_bh_extract_menu_routes.py
import json
import os
import time

if "RUN_DIR" not in globals():
    raise SystemExit("请通过 run_audit.py 启动；或手动在脚本顶部设置 RUN_DIR。")

run_dir = RUN_DIR
runtime = RUNTIME
entry = runtime["entryUrl"]
wait_s = int(runtime.get("waitMenuSeconds", 30))
selector = runtime.get("menuRootSelector", ".ant-menu-root")

os.makedirs(run_dir, exist_ok=True)

new_tab(entry)
wait_for_load()

# Wait until menu root appears (login / slow render)
deadline = time.time() + wait_s
menu_ready = False
while time.time() < deadline:
    ok = js(
        f"""(function(){{
      return !!document.querySelector({json.dumps(selector)});
    }})()"""
    )
    if ok:
        menu_ready = True
        break
    time.sleep(1)

if not menu_ready:
    raise SystemExit(f"超时 {wait_s}s：未找到 {selector}。请确认已登录且侧栏已渲染。")

time.sleep(1)

# Scroll sidebar and expand submenus before extract
js(
    f"""(function(){{
  const root = document.querySelector({json.dumps(selector)});
  if (!root) return;
  const scrollEl = root.closest('.ant-layout-sider') || root.parentElement;
  if (scrollEl) scrollEl.scrollTop = 0;
  root.querySelectorAll('.ant-menu-submenu').forEach(li => {{
    if (!li.classList.contains('ant-menu-submenu-open')) {{
      li.querySelector('.ant-menu-submenu-title')?.click();
    }}
  }});
}})()"""
)
time.sleep(0.8)

routes = js(
    f"""(function(){{
  function norm(s){{ return (s||'').trim().replace(/\\s+/g,' '); }}
  const root = document.querySelector({json.dumps(selector)});
  if (!root) return {{ok:false, err:'no menu root', routes:[]}};
  const out = [];
  for (const li of root.children) {{
    if (li.classList.contains('ant-menu-item')) {{
      const t = norm(li.querySelector('.ant-menu-title-content')?.innerText);
      if (t) out.push({{l1: t, l2: null}});
    }} else if (li.classList.contains('ant-menu-submenu')) {{
      const l1 = norm(li.querySelector('.ant-menu-submenu-title .ant-menu-title-content')?.innerText);
      if (!l1) continue;
      if (!li.classList.contains('ant-menu-submenu-open')) {{
        li.querySelector('.ant-menu-submenu-title')?.click();
      }}
      const subs = li.querySelectorAll('ul.ant-menu-sub .ant-menu-item');
      if (subs.length === 0) {{
        out.push({{l1: l1, l2: null}});
      }} else {{
        subs.forEach(c => {{
          const l2 = norm(c.querySelector('.ant-menu-title-content')?.innerText);
          if (l2) out.push({{l1: l1, l2: l2}});
        }});
      }}
    }}
  }}
  return {{ok:true, routes: out}};
}})()"""
)

if not routes or not routes.get("ok"):
    raise SystemExit("extract failed: " + str(routes))

path = os.path.join(run_dir, "menu_routes.json")
with open(path, "w", encoding="utf-8") as f:
    json.dump(routes["routes"], f, ensure_ascii=False, indent=2)

meta = {
    "entryUrl": entry,
    "routeCount": len(routes["routes"]),
    "projectLabel": runtime.get("projectLabel", ""),
}
with open(os.path.join(run_dir, "extract_meta.json"), "w", encoding="utf-8") as f:
    json.dump(meta, f, ensure_ascii=False, indent=2)

print("WROTE", path, "count=", len(routes["routes"]))
