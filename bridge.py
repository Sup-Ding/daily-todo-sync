#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Sync tasks.md (phone) with PaperTodo data.json (PC) via PaperTodo MCP."""
import json
import os
import queue
import re
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

def resolve_dir():
    """优先用命令行参数；参数无效（如 bat 尾斜杠被 cmd 吞掉引号）时回退到脚本自身目录。"""
    if len(sys.argv) > 1:
        candidate = Path(sys.argv[1])
        if (candidate / "data.json").exists():
            return candidate.resolve()
    return Path(__file__).resolve().parent


DIR = resolve_dir()
DATA = DIR / "data.json"
MD = DIR / "tasks.md"
STATE = DIR / ".bridge-state.json"
LOG = DIR / "bridge-log.txt"
EXE_ENV = "BRIDGE_PAPERTODO_EXE"

TASK_RE = re.compile(r"^\s*[-*]\s+\[([ xX/])\]\s+(.*?)\s*$")


def task_key(text):
    """Identity key: ignore completion stamps TaskForge appends on check-off."""
    value = re.sub(r"\s*\[completion::[^\]]*\]", "", text)
    value = re.sub(r"\s*[✅✔]\s*\d{4}-\d{2}-\d{2}", "", value)
    return value.strip()


def log(msg):
    line = f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {msg}"
    try:
        with LOG.open("a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass
    print(line)


def find_exe():
    """按顺序查找 PaperTodo.exe：环境变量 → 本目录 → 上层目录。"""
    env = os.environ.get(EXE_ENV)
    if env and Path(env).exists():
        return Path(env)
    for pattern in ("PaperTodo*.exe", "../PaperTodo*.exe"):
        for p in sorted(DIR.glob(pattern)):
            return p
    return None


def paper_is_running():
    try:
        out = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq PaperTodo*"],
            capture_output=True, text=True, encoding="gbk", errors="replace", timeout=10,
        ).stdout or ""
        return "PaperTodo" in out and "No tasks" not in out
    except Exception:
        return False


class MCP:
    def __init__(self, exe):
        self.exe = exe
        self.q = queue.Queue()
        self.p = None
        self.n = 0

    def __enter__(self):
        self.p = subprocess.Popen(
            [str(self.exe), "--mcp"], stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=0,
        )
        threading.Thread(target=self._read, daemon=True).start()
        self._send({
            "jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05", "capabilities": {},
                "clientInfo": {"name": "daily-todo-bridge", "version": "1.0"},
            },
        })
        if "result" not in self._wait(1, 15):
            raise RuntimeError("MCP initialize failed")
        self._send({"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}})
        return self

    def _read(self):
        for line in self.p.stdout:
            try:
                self.q.put(json.loads(line.decode("utf-8", "replace")))
            except Exception:
                pass

    def _send(self, obj):
        self.p.stdin.write((json.dumps(obj, ensure_ascii=False) + "\n").encode("utf-8"))
        self.p.stdin.flush()

    def _wait(self, wanted, timeout=20):
        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                msg = self.q.get(timeout=deadline - time.time())
            except Exception:
                break
            if msg.get("id") == wanted:
                return msg
        return {"error": "timeout"}

    def call(self, name, args):
        self.n += 1
        ident = 100 + self.n
        self._send({
            "jsonrpc": "2.0", "id": ident, "method": "tools/call",
            "params": {"name": name, "arguments": args},
        })
        r = self._wait(ident)
        if "error" in r:
            raise RuntimeError(f"{name}: {r['error']}")
        result = r.get("result", {})
        if result.get("isError"):
            text = result.get("content", [{}])[0].get("text", "unknown error")
            raise RuntimeError(f"{name}: {text}")
        return result

    def __exit__(self, *args):
        if self.p:
            try:
                self.p.terminate()
            except Exception:
                pass


def load_json():
    with DATA.open(encoding="utf-8") as f:
        return json.load(f)


def pc_items(data=None):
    data = data or load_json()
    papers = data.get("papers", data.get("Papers", []))
    result = []
    for paper in papers:
        ptype = paper.get("type", paper.get("Type", ""))
        if ptype != "todo":
            continue
        pid = paper.get("id", paper.get("Id"))
        for item in paper.get("items", paper.get("Items", [])):
            text = str(item.get("text", item.get("Text", ""))).strip()
            if not text:
                continue
            result.append({
                "paper_id": pid,
                "todo_id": item.get("id", item.get("Id")),
                "text": text,
                "done": bool(item.get("done", item.get("Done", False))),
            })
    return result


def parse_md():
    if not MD.exists():
        return None
    result = []
    for line in MD.read_text(encoding="utf-8").splitlines():
        m = TASK_RE.match(line)
        if not m:
            continue
        text = m.group(2).strip()
        if text and not text.startswith("#"):
            result.append({"text": text, "done": m.group(1).lower() == "x"})
    return result


def write_md(items):
    lines = [
        "# 每日待办",
        "",
        "> 手机端在此勾选或新增任务；电脑端会自动同步，请勿改动本说明行。",
        "",
    ]
    for item in items:
        lines.append(f"- [{'x' if item['done'] else ' '}] {item['text']}")
    lines.append("")
    tmp = MD.with_suffix(".md.tmp")
    tmp.write_text("\n".join(lines), encoding="utf-8")
    tmp.replace(MD)


def load_state():
    if not STATE.exists():
        return []
    try:
        with STATE.open(encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def save_state(items):
    with STATE.open("w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)


def apply_file_fallback(changes):
    data = load_json()
    papers = data.get("papers", data.get("Papers", []))
    target_paper = next(
        (p for p in papers if p.get("type", p.get("Type", "")) == "todo"), None
    )
    lookup = {}
    for paper in papers:
        if paper.get("type", paper.get("Type", "")) != "todo":
            continue
        for item in paper.get("items", paper.get("Items", [])):
            key = str(item.get("text", item.get("Text", ""))).strip()
            lookup.setdefault(key, []).append((paper, item))
    for kind, item, extra in changes:
        if kind == "delete":
            for _, target in lookup.get(item["text"], [])[:1]:
                target_parent = next((p for p in papers if target in p.get("items", p.get("Items", []))), None)
                if target_parent is not None:
                    target_parent["items" if "items" in target_parent else "Items"].remove(target)
        elif kind == "done":
            for _, target in lookup.get(item["text"], [])[:1]:
                target["done" if "done" in target else "Done"] = extra
        elif kind == "add" and target_paper is not None:
            key = "items" if "items" in target_paper else "Items"
            target_paper.setdefault(key, []).append({
                "id": os.urandom(16).hex(),
                "text": extra["text"],
                "done": extra.get("done", False),
                "order": len(target_paper[key]),
            })
    with DATA.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def main():
    if not DATA.exists():
        log("ERROR: data.json 不存在，跳过同步")
        return 2
    current = pc_items()
    md = parse_md()
    if md is None:
        write_md(current)
        save_state(current)
        log(f"首次运行：已从电脑生成 tasks.md（{len(current)} 条）")
        return 0
    if not md and current and load_state():
        log("ERROR: tasks.md 为空但电脑有待办，拒绝清空，请检查文件")
        return 3

    old = load_state()
    old_map = {task_key(e["text"]): bool(e.get("done", False)) for e in old}
    new_map = {}
    for e in md:
        new_map.setdefault(task_key(e["text"]), e)
    index = {}
    for item in current:
        index.setdefault(task_key(item["text"]), []).append(item)

    changes = []
    for text in old_map:
        if text not in new_map and text in index:
            changes.append(("delete", index[text][0], None))
    for key, entry in new_map.items():
        done = entry["done"]
        if key in old_map and old_map[key] != done and key in index:
            changes.append(("done", index[key][0], done))
        elif key not in old_map:
            changes.append(("add", None, {"text": entry["text"], "done": done}))

    if changes:
        exe = find_exe()
        if exe and not paper_is_running():
            apply_file_fallback(changes)
            log("PaperTodo 未运行：已直接更新 data.json（共 %d 项）" % len(changes))
        elif exe:
            try:
                with MCP(exe) as client:
                    pid = current[0]["paper_id"] if current else None
                    if not pid:
                        listed = client.call("list_papers", {"type": "todo"})
                        text = json.dumps(listed, ensure_ascii=False)
                        found = re.search(r"[0-9a-f]{32}", text)
                        if not found:
                            raise RuntimeError("找不到待办纸片")
                        pid = found.group(0)
                    for kind, item, extra in changes:
                        if kind == "delete":
                            client.call("delete_todo", {"paper_id": pid, "todo_id": item["todo_id"]})
                        elif kind == "done":
                            client.call("update_todo", {"paper_id": pid, "todo_id": item["todo_id"], "done": extra})
                        elif kind == "add":
                            client.call("add_todos", {"paper_id": pid, "todos": [extra]})
                log("已通过 MCP 应用到 PaperTodo（共 %d 项）" % len(changes))
            except Exception as exc:
                log("ERROR: MCP 应用失败：%s" % exc)
                log("请在 PaperTodo：设置 → 工作区与数据 → MCP 本地接口，启用并勾选写入/删除权限")
                return 4
        else:
            log("ERROR: 找不到 PaperTodo.exe，无法应用手机改动")
            return 5
        time.sleep(1)

    fresh = pc_items()
    write_md(fresh)
    save_state(fresh)
    log("同步完成：tasks.md %d 条，电脑 %d 条" % (len(fresh), len(current)))
    return 0


def log_external(kind, detail_file=None):
    """由 bat 调用，把 git 失败详情以 UTF-8 统一写入日志，避免编码混乱。"""
    labels = {"pull": "git pull 失败（网络断开或令牌失效）",
              "push": "git push 失败（网络断开或令牌无写权限）"}
    log("ERROR: " + labels.get(kind, "git 操作失败"))
    if detail_file:
        try:
            d = Path(detail_file)
            if d.exists():
                for line in d.read_text(encoding="utf-8", errors="replace").splitlines():
                    if line.strip():
                        log("  " + line.strip()[:300])
        except Exception:
            pass
    return 1


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--log-external":
        sys.exit(log_external(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None))
    try:
        sys.exit(main())
    except Exception as exc:
        log("ERROR: 未预期异常：%s" % exc)
        sys.exit(9)
