# Step 2: traverse menu_routes.json -> traverse_result.json + screenshots/
import json
import os
import re
import time

if "RUN_DIR" not in globals():
    raise SystemExit("Use run_audit.py to start this script.")

run_dir = RUN_DIR
runtime = RUNTIME
entry = runtime["entryUrl"]
shot_dir = runtime["screenshotDir"]
os.makedirs(shot_dir, exist_ok=True)

routes = json.load(open(os.path.join(run_dir, "menu_routes.json"), encoding="utf-8"))


def slug(s):
    s = re.sub(r"[^\w\u4e00-\u9fff]+", "_", s or "")
    return s.strip("_")[:60] or "page"


def click_menu(l1, l2=None):
    return js(
        "(function(l1, l2){"
        + "function norm(s){return (s||'').trim().replace(/\\s+/g,' ');}"
        + "const root=document.querySelector('.ant-menu-root');"
        + "if(!root)return {ok:false,err:'no menu'};"
        + "for(const li of root.children){"
        + " if(li.classList.contains('ant-menu-item')){"
        + "  const t=norm(li.querySelector('.ant-menu-title-content')?.innerText);"
        + "  if(t===l1&&!l2){li.click();return {ok:true};}"
        + " }else if(li.classList.contains('ant-menu-submenu')){"
        + "  const t1=norm(li.querySelector('.ant-menu-submenu-title .ant-menu-title-content')?.innerText);"
        + "  if(t1===l1){"
        + "   if(l2){"
        + "    if(!li.classList.contains('ant-menu-submenu-open')) li.querySelector('.ant-menu-submenu-title')?.click();"
        + "    for(const c of li.querySelectorAll('ul.ant-menu-sub .ant-menu-item')){"
        + "     const t2=norm(c.querySelector('.ant-menu-title-content')?.innerText);"
        + "     if(t2===l2){c.click();return {ok:true};}"
        + "    }"
        + "    return {ok:false,err:'child not found'};"
        + "   }else{li.querySelector('.ant-menu-submenu-title')?.click();return {ok:true};}"
        + "  }"
        + " }"
        + "}"
        + "return {ok:false,err:'l1 not found'};"
        + "})(" + json.dumps(l1, ensure_ascii=False) + "," + json.dumps(l2, ensure_ascii=False) + ")"
    )


def install_console_hooks():
    js(
        """(function(){
  if (window.__bh_console_installed) return;
  window.__bh_console_installed = true;
  window.__bh_logs = [];
  function push(level, msg) {
    window.__bh_logs.push({level, msg: String(msg).slice(0,500), t: Date.now()});
    if (window.__bh_logs.length > 100) window.__bh_logs.shift();
  }
  ['error','warn'].forEach(function(level){
    var orig = console[level];
    console[level] = function(){
      push(level, Array.from(arguments).map(String).join(' '));
      return orig.apply(console, arguments);
    };
  });
  window.addEventListener('error', function(e){
    push('uncaught', (e.message || '') + ' @ ' + (e.filename||'') + ':' + (e.lineno||''));
  });
  window.addEventListener('unhandledrejection', function(e){
    push('rejection', String(e.reason || e));
  });
})()"""
    )


def reset_console_logs():
    js("""(function(){ window.__bh_logs = []; })()""")


def page_health():
    return js(
        """(function(){
      const url = location.href;
      const main = document.querySelector('.ant-layout-content') || document.querySelector('#app') || document.body;
      const text = main && main.innerText ? main.innerText.trim() : '';
      const errors = [];
      document.querySelectorAll('.ant-message-error, .ant-notification-notice-error, .ant-alert-error').forEach(el => {
        const t = (el.innerText||'').trim();
        if (t) errors.push(t.slice(0,200));
      });
      const spinners = document.querySelectorAll('.ant-spin-spinning').length;
      const empty = text.length < 20;
      const has404 = text.indexOf('404') >= 0 || url.indexOf('404') >= 0;
      const logs = window.__bh_logs ? window.__bh_logs.slice(-8) : [];
      return {url, textLen: text.length, empty, has404, spinners, errors: errors.slice(0,5), title: document.title || '', hasMenu: !!document.querySelector('.ant-menu-root'), consoleLogs: logs};
    })()"""
    )


new_tab(entry)
wait_for_load()
time.sleep(2)
install_console_hooks()

visited = []
bugs = []
prev_url = None
bug_id = 0
fail_clicks = 0

for item in routes:
    l1, l2 = item["l1"], item.get("l2")
    path = f"{l1}>{l2}" if l2 else l1
    reset_console_logs()
    click = click_menu(l1, l2)
    time.sleep(0.8)
    wait_for_load()
    time.sleep(1.2)
    health = page_health()
    visited.append({"path": path, "click": click, "health": health})
    issues = []
    if not (click or {}).get("ok"):
        fail_clicks += 1
        issues.append(("P1", "menu click failed", str((click or {}).get("err"))))
    h = health or {}
    if h.get("has404"):
        issues.append(("P1", "404 on page or API", ""))
    if h.get("empty"):
        issues.append(("P1", "empty main content", "textLen=" + str(h.get("textLen"))))
    if h.get("spinners", 0) > 2:
        issues.append(("P2", "many spinners", str(h.get("spinners"))))
    for e in h.get("errors") or []:
        issues.append(("P1", "visible error toast", e))
    for log in h.get("consoleLogs") or []:
        lvl = (log or {}).get("level", "")
        msg = str((log or {}).get("msg", ""))
        if "Warning: `info.item` is deprecated" in msg:
            continue
        if lvl in ("error", "uncaught", "rejection"):
            issues.append(("P2", "console", json.dumps(log, ensure_ascii=False)))
    if prev_url and h.get("url") == prev_url and l2:
        issues.append(("P2", "URL unchanged after submenu", h.get("url")))
    if l2 and not h.get("hasMenu"):
        issues.append(("P2", "sidebar menu missing after nav", h.get("url")))
    prev_url = h.get("url")
    if issues:
        shot_name = slug(path) + ".png"
        shot_path = os.path.join(shot_dir, shot_name)
        try:
            capture_screenshot(shot_path)
            shot = "screenshots/" + shot_name
        except Exception:
            shot = "(screenshot failed)"
        for sev, phenom, detail in issues:
            bug_id += 1
            bugs.append(
                {
                    "id": bug_id,
                    "path": path,
                    "url": h.get("url"),
                    "severity": sev,
                    "phenomenon": phenom,
                    "detail": detail,
                    "screenshot": shot,
                    "repro": "sidebar: " + path,
                }
            )

result_path = os.path.join(run_dir, "traverse_result.json")
json.dump({"visited": visited, "bugs": bugs, "failClicks": fail_clicks}, open(result_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("DONE", len(visited), len(bugs), result_path)
