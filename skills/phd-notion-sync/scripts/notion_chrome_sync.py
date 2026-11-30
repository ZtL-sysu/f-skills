#!/usr/bin/python3
"""
Notion sync helper using macOS Google Chrome (logged-in session) + AppleScript.

Prerequisite:
  Google Chrome -> View -> Developer -> Allow JavaScript from Apple Events
"""

import argparse
import json
import subprocess
import sys
import time


AS_EXEC_TEMPLATE = r'''on run argv
  set urlMatch to item 1 of argv
  set tabIndexTarget to (item 2 of argv) as integer
  set jsCode to item 3 of argv
  tell application "Google Chrome"
    set seen to 0
    repeat with w in windows
      repeat with t in tabs of w
        if (URL of t) contains urlMatch then
          set seen to seen + 1
          if seen is tabIndexTarget then
            return execute t javascript jsCode
          end if
        end if
      end repeat
    end repeat
    return "__NO_MATCHING_TAB__"
  end tell
end run'''


def run_js(url_match: str, js_code: str, tab_occurrence: int = 1) -> str:
    res = subprocess.run(
        ["osascript", "-e", AS_EXEC_TEMPLATE, url_match, str(tab_occurrence), js_code],
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        err = res.stderr.strip()
        if "(12)" in err or "Allow JavaScript from Apple Events" in err or "允许 Apple 事件中的 JavaScript" in err:
            raise RuntimeError(
                "Chrome 未开启 AppleScript JavaScript 权限。请勾选：查看 > 开发者 > 允许 Apple 事件中的 JavaScript。\n"
                f"原始错误：{err}"
            )
        raise RuntimeError(f"osascript failed (rc={res.returncode}): {err}")
    out = res.stdout.strip()
    if out == "__NO_MATCHING_TAB__":
        raise RuntimeError(f"未在 Google Chrome 中找到包含 '{url_match}' 的第 {tab_occurrence} 个标签页。")
    return out


def cmd_list(args: argparse.Namespace) -> None:
    js = r'''(() => {
      const blocks = Array.from(document.querySelectorAll('[data-block-id]')).map((el, i) => {
        const ce = el.querySelector('[contenteditable="true"]');
        return {
          i,
          id: el.getAttribute('data-block-id'),
          editable: !!ce,
          text: (ce ? ce.innerText : el.innerText || '').trim().slice(0, 120)
        };
      }).filter(b => b.editable);
      return JSON.stringify({
        url: location.href,
        title: document.title,
        hasLoginBanner: document.body.innerText.includes('Sign up or login to edit'),
        editableBlocks: blocks
      }, null, 2);
    })()'''
    print(run_js(args.url_match, js, args.tab))


SCROLLER_EXPR = "Array.from(document.querySelectorAll('.notion-scroller.vertical')).sort((a,b)=>b.scrollHeight-a.scrollHeight)[0] || document.scrollingElement"


def ensure_block_visible(url_match: str, block_id: str, tab: int = 1) -> bool:
    check_js = f'document.querySelector(`[data-block-id="{block_id}"] [contenteditable="true"]`) ? "YES" : "NO"'
    if run_js(url_match, check_js, tab) == "YES":
        return True
    height_str = run_js(
        url_match,
        f"(() => {{ const s = {SCROLLER_EXPR}; return s ? String(s.scrollHeight) : '2400'; }})()",
        tab,
    )
    max_h = max(int(float(height_str or "0")), 2400)
    for pos in range(0, max_h + 400, 300):
        run_js(
            url_match,
            f"(() => {{ const s = {SCROLLER_EXPR}; if (s) s.scrollTop = {pos}; return 'ok'; }})()",
            tab,
        )
        time.sleep(0.35)
        if run_js(url_match, check_js, tab) == "YES":
            return True
    return False


def update_single_block(url_match: str, block_id: str, text: str, tab: int = 1) -> dict:
    if "\n" in text:
        raise ValueError(
            f"Block {block_id} contains raw newline '\\n'. Notion truncates insertText after '\\n'; "
            "join fields with ' ｜ ' or split into separate blocks."
        )
    if not ensure_block_visible(url_match, block_id, tab):
        return {"ok": False, "blockId": block_id, "err": "block not found after scrolling"}
    payload = json.dumps({"blockId": block_id, "text": text}, ensure_ascii=False)
    js = f'''(() => {{
      const {{ blockId, text }} = {payload};
      const block = document.querySelector(`[data-block-id="${{blockId}}"]`);
      if (!block) return JSON.stringify({{ ok: false, blockId, err: "block not found" }});
      block.scrollIntoView({{ block: "center" }});
      const ce = block.querySelector('[contenteditable="true"]');
      if (!ce) return JSON.stringify({{ ok: false, blockId, err: "no contenteditable" }});
      const rect = ce.getBoundingClientRect();
      const cx = rect.left + Math.min(20, Math.max(2, rect.width / 2));
      const cy = rect.top + Math.max(2, rect.height / 2);
      for (const type of ['pointerdown', 'mousedown', 'pointerup', 'mouseup', 'click']) {{
        ce.dispatchEvent(new MouseEvent(type, {{ bubbles: true, cancelable: true, clientX: cx, clientY: cy, view: window }}));
      }}
      ce.focus();
      const sel = window.getSelection();
      const range = document.createRange();
      range.selectNodeContents(ce);
      sel.removeAllRanges();
      sel.addRange(range);
      const bd = new InputEvent('beforeinput', {{ bubbles: true, cancelable: true, inputType: 'deleteContentBackward' }});
      if (ce.dispatchEvent(bd)) document.execCommand('delete', false);
      const bi = new InputEvent('beforeinput', {{ bubbles: true, cancelable: true, inputType: 'insertText', data: text }});
      if (ce.dispatchEvent(bi)) document.execCommand('insertText', false, text);
      return JSON.stringify({{ ok: true, blockId, len: ce.innerText.length, head: ce.innerText.slice(0, 60) }});
    }})()'''
    return json.loads(run_js(url_match, js, tab))


def cmd_update(args: argparse.Namespace) -> None:
    with open(args.spec, "r", encoding="utf-8") as f:
        specs = json.load(f)
    results = []
    for item in specs:
        res = update_single_block(args.url_match, item["block_id"], item["text"], args.tab)
        results.append(res)
        print(json.dumps(res, ensure_ascii=False))
        time.sleep(0.25)

    if args.wait > 0:
        time.sleep(args.wait)
        verify_tab = args.verify_tab or args.tab
        ok_count = 0
        for item in specs:
            bid = item["block_id"]
            expected = item["text"]
            if not ensure_block_visible(args.url_match, bid, verify_tab):
                print(f"[MISSING] {bid} not found on tab #{verify_tab}", file=sys.stderr)
                continue
            vjs = f'''(() => {{
              const ce = document.querySelector(`[data-block-id="{bid}"] [contenteditable="true"]`);
              return ce ? ce.innerText : "__NO_CE__";
            }})()'''
            actual = run_js(args.url_match, vjs, verify_tab)
            matched = actual.strip() == expected.strip()
            if matched:
                ok_count += 1
            else:
                print(f"[MISMATCH] {bid}: expected len={len(expected)}, got len={len(actual)}", file=sys.stderr)
        print(f"Verified {ok_count}/{len(specs)} blocks on tab #{verify_tab}.")
        if ok_count != len(specs):
            sys.exit(2)


def main() -> None:
    p = argparse.ArgumentParser(description="Sync PhD research progress to Notion via Chrome AppleScript")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_list = sub.add_parser("list", help="List editable blocks in the matching Chrome Notion tab")
    p_list.add_argument("--url-match", required=True, help="Substring of Notion page URL (e.g. page ID)")
    p_list.add_argument("--tab", type=int, default=1, help="Which matching tab occurrence (default: 1)")
    p_list.set_defaults(func=cmd_list)

    p_upd = sub.add_parser("update", help="Update blocks from a JSON spec and verify persistence")
    p_upd.add_argument("--url-match", required=True, help="Substring of Notion page URL (e.g. page ID)")
    p_upd.add_argument("--spec", required=True, help="JSON file of [{block_id, text}, ...]")
    p_upd.add_argument("--tab", type=int, default=1, help="Tab occurrence to write to (default: 1)")
    p_upd.add_argument("--verify-tab", type=int, default=0, help="Tab occurrence to verify on (default: same as --tab)")
    p_upd.add_argument("--wait", type=float, default=3.0, help="Seconds to wait before verification (default: 3.0)")
    p_upd.set_defaults(func=cmd_update)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
