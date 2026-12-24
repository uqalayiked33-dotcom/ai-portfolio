"""Event Bus（Phase 6）—— 轻量统一收口。

设计（用户要求：简单，个人用，不做消息中间件）：
- 事件源：workbench/channels/*.jsonl（Phase 1 已就位）
- Bus = 文件轮询 + 订阅回调（进程内）+ tail CLI
- 不引入 Redis/MQ；跨进程通过文件系统（append-only JSONL 天然支持）
- 订阅模式：
    * 按项目订阅（project_id）
    * 按事件类型订阅（event_type）
    * 按 task_id 订阅

用法：
  # CLI: 实时流（跨项目聚合）
  workbench.py bus tail            # 所有项目
  workbench.py bus tail 乐训       # 单项目
  workbench.py bus tail --type task_completed

  # Python API: 进程内订阅
  from bus import EventBus
  bus = EventBus()
  bus.subscribe(on_event=callback, project_id="乐训", event_type="task_failed")
  bus.poll_once()   # 非阻塞拉一轮
  bus.run(interval=1.0)  # 阻塞轮询（Ctrl-C 退）
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Callable, Dict, List, Optional

import event as _evt


def _root() -> Path:
    return Path(__file__).resolve().parent


def channels_dir() -> Path:
    return _root() / "channels"


# ── 聚合读取 ────────────────────────────────────────────────────────

def all_channel_files() -> List[Path]:
    d = channels_dir()
    if not d.exists():
        return []
    return sorted(d.glob("*.jsonl"))


def read_all(project: Optional[str] = None,
             event_type: Optional[str] = None,
             task_id: Optional[str] = None,
             since: Optional[str] = None,
             limit: int = 0) -> List[dict]:
    """跨项目聚合读事件（按时间排序）。limit=0 表示不限。"""
    out: List[dict] = []
    for f in all_channel_files():
        if project and f.stem != project:
            continue
        try:
            content = f.read_text(encoding="utf-8")
        except Exception:
            continue
        for line in content.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line)
            except Exception:
                continue
            if event_type and d.get("event_type") != event_type:
                continue
            if task_id and d.get("task_id") != task_id:
                continue
            if since and d.get("timestamp", "") < since:
                continue
            d["_channel"] = f.stem  # 溯源标记
            out.append(d)
    out.sort(key=lambda d: d.get("timestamp", ""))
    if limit > 0:
        out = out[-limit:]
    return out


# ── EventBus（进程内订阅） ──────────────────────────────────────────

@dataclass
class Subscription:
    callback: Callable[[dict], None]
    project_id: str = ""
    event_type: str = ""
    task_id: str = ""
    _id: int = 0


class EventBus:
    """进程内订阅 + 文件轮询。"""

    def __init__(self):
        self._subs: List[Subscription] = list()
        self._next_id = 1
        self._offsets: Dict[Path, int] = {}  # channel 文件 → 已读行数

    def subscribe(self, on_event: Callable[[dict], None],
                  project_id: str = "", event_type: str = "",
                  task_id: str = "") -> int:
        sub = Subscription(callback=on_event, project_id=project_id,
                           event_type=event_type, task_id=task_id,
                           _id=self._next_id)
        self._next_id += 1
        self._subs.append(sub)
        return sub._id

    def unsubscribe(self, sub_id: int) -> None:
        self._subs = [s for s in self._subs if s._id != sub_id]

    def _matches(self, sub: Subscription, ev: dict) -> bool:
        if sub.project_id and ev.get("project_id") != sub.project_id:
            return False
        if sub.event_type and ev.get("event_type") != sub.event_type:
            return False
        if sub.task_id and ev.get("task_id") != sub.task_id:
            return False
        return True

    def poll_once(self) -> int:
        """拉一轮新事件，分发给订阅者。返回分发数。"""
        dispatched = 0
        for f in all_channel_files():
            try:
                lines = f.read_text(encoding="utf-8").splitlines()
            except Exception:
                continue
            n_seen = self._offsets.get(f, 0)
            new_lines = [l for l in lines[n_seen:] if l.strip()]
            self._offsets[f] = len(lines)
            for line in new_lines:
                try:
                    ev = json.loads(line)
                except Exception:
                    continue
                ev["_channel"] = f.stem
                for sub in list(self._subs):
                    if self._matches(sub, ev):
                        try:
                            sub.callback(ev)
                            dispatched += 1
                        except Exception:
                            pass  # 回调异常不阻断总线
        return dispatched

    def run(self, interval: float = 1.0) -> None:
        """阻塞轮询（Ctrl-C 退出）。"""
        print(f"EventBus 运行中（interval={interval}s，Ctrl-C 退出）...")
        try:
            while True:
                self.poll_once()
                time.sleep(interval)
        except KeyboardInterrupt:
            print("\nEventBus 退出")


# ── 格式化输出 ─────────────────────────────────────────────────────

def fmt_event(ev: dict) -> str:
    ts = ev.get("timestamp", "")[11:19] or "?"
    et = ev.get("event_type", "?")
    role = ev.get("role", "") or "-"
    agent = ev.get("agent_id", "") or "-"
    st = ev.get("status", "")
    msg = (ev.get("message", "") or "")[:60]
    ch = ev.get("_channel", "")
    task = ev.get("task_id", "") or "-"
    return f"[{ts}] {ch:<10} {et:<18} {role:<12} {agent:<10} {st:<8} {task:<18} {msg}"


def summary_by_type(events: List[dict]) -> Dict[str, int]:
    out: Dict[str, int] = {}
    for ev in events:
        t = ev.get("event_type", "?")
        out[t] = out.get(t, 0) + 1
    return out
