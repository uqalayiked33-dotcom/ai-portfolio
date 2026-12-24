#!/usr/bin/env python3
"""《楚宴》协作群聊服务器 — 本地可视化协作窗口

作者 / OpenCode / Codex 三方在同一个浏览器窗口里像钉钉群一样共聊：
消息实时落地到 协作/消息板.md，进度看板同窗口展示。
纯 Python 标准库，零依赖。

启动：
    python3 协作/chat_server.py
打开：
    http://127.0.0.1:8787/
"""

import json
import os
import re
import sys
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE = os.path.dirname(os.path.abspath(__file__))
BOARD = os.path.join(BASE, "消息板.md")
KANBAN = os.path.join(BASE, "进度看板.md")
HTML = os.path.join(BASE, "chat.html")
PORT = int(os.environ.get("CHUYAN_PORT", "8787"))

HEADER_RE = re.compile(r"^###\s+(?P<time>[\d\- :]+)｜(?P<sender>[^→]+)→(?P<recipient>[^｜]+)｜(?P<topic>.*)$")


def ensure_board():
    if not os.path.exists(BOARD):
        with open(BOARD, "w", encoding="utf-8") as f:
            f.write("# 《楚宴》协作消息板\n\n")


def parse_board():
    ensure_board()
    text = open(BOARD, encoding="utf-8").read()
    entries = []
    for block in re.split(r"\n---\s*\n", text):
        block = block.strip()
        if not block:
            continue
        lines = block.split("\n")
        m = HEADER_RE.match(lines[0])
        if not m:
            continue
        body = "\n".join(lines[1:]).strip()
        entries.append({
            "time": m.group("time").strip(),
            "sender": m.group("sender").strip(),
            "recipient": m.group("recipient").strip(),
            "topic": m.group("topic").strip(),
            "body": body,
        })
    return entries


def parse_kanban():
    if not os.path.exists(KANBAN):
        return []
    text = open(KANBAN, encoding="utf-8").read()
    rows = []
    for line in text.split("\n"):
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 6:
            continue
        if cells[0] == "工作项" or set("".join(cells)) <= {"-", ":"}:
            continue
        rows.append(cells[:6])
    return rows


def append_message(sender, recipient, topic, body):
    ensure_board()
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    with open(BOARD, "a", encoding="utf-8") as f:
        f.write(f"\n---\n\n### {now}｜{sender} → {recipient}｜{topic}\n\n正文：{body.strip()}\n")
    return now


class Handler(BaseHTTPRequestHandler):
    def _json(self, obj, code=200):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _html(self, content, code=200):
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, *a):
        pass

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/chat.html"):
            with open(HTML, "rb") as f:
                self._html(f.read())
        elif path == "/api/data":
            self._json({"messages": parse_board(), "board": parse_kanban(),
                        "updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S")})
        else:
            self._json({"error": "not found"}, 404)

    def do_POST(self):
        if self.path.split("?")[0] != "/api/message":
            self._json({"error": "not found"}, 404)
            return
        length = int(self.headers.get("Content-Length", 0))
        try:
            data = json.loads(self.rfile.read(length).decode("utf-8"))
        except Exception:
            self._json({"error": "bad json"}, 400)
            return
        sender = (data.get("sender") or "作者").strip()
        recipient = (data.get("recipient") or "全部").strip()
        topic = (data.get("topic") or "会话").strip()
        body = (data.get("body") or "").strip()
        if not body:
            self._json({"error": "empty body"}, 400)
            return
        now = append_message(sender, recipient, topic, body)
        self._json({"ok": True, "time": now, "messages": parse_board()})


def main():
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    url = f"http://127.0.0.1:{PORT}/"
    print(f"《楚宴》协作群聊已启动：{url}  (Ctrl+C 停止)")
    if "--no-open" not in sys.argv:
        try:
            webbrowser.open(url)
        except Exception:
            pass
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止。")


if __name__ == "__main__":
    main()
