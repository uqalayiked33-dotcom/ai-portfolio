"""统一 Agent Event Schema（Phase 1）。

Event 是系统的真实状态源（机器读）；state/*.md 降级为人类可读镜像。
Channel 位置：<workdir>/channels/<project_id>.jsonl（append-only）。

设计原则：
- append-only，不修改历史事件
- 每行一个 JSON
- 8 个 event_type 常量
- Event 是 dataclass，可 JSON 序列化
- 镜像条件与 log_exchange 一致：workdir 不在工作台子树时镜像到协作平台 channels/
"""

from __future__ import annotations

import json
import os
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

# ── 8 个 event_type 常量 ───────────────────────────────────────────

EVT_TASK_CREATED = "task_created"
EVT_TASK_ASSIGNED = "task_assigned"
EVT_TASK_STARTED = "task_started"
EVT_PROGRESS_UPDATE = "progress_update"
EVT_BLOCKED = "blocked"
EVT_APPROVAL_REQUIRED = "approval_required"
EVT_TASK_COMPLETED = "task_completed"
EVT_TASK_FAILED = "task_failed"

ALL_EVENT_TYPES = frozenset({
    EVT_TASK_CREATED,
    EVT_TASK_ASSIGNED,
    EVT_TASK_STARTED,
    EVT_PROGRESS_UPDATE,
    EVT_BLOCKED,
    EVT_APPROVAL_REQUIRED,
    EVT_TASK_COMPLETED,
    EVT_TASK_FAILED,
})


# ── Event 数据结构 ──────────────────────────────────────────────────

@dataclass
class Event:
    event_id: str
    task_id: str
    project_id: str
    agent_id: str
    role: str
    model_id: str
    event_type: str
    status: str
    timestamp: str
    message: str
    artifacts: List[str] = field(default_factory=list)
    requires_action: bool = False
    parent_event_id: Optional[str] = None
    extra: Dict[str, Any] = field(default_factory=dict)

    def to_jsonl(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False)

    @staticmethod
    def from_jsonl(line: str) -> "Event":
        return Event(**json.loads(line))


# ── 路径解析 ────────────────────────────────────────────────────────

def _resolve_workbench_root() -> Path:
    """协作平台 workbench 根目录（workbench.py 所在）。"""
    # event.py 与 workbench.py 在同一目录；用本文件位置反推 ROOT
    return Path(__file__).resolve().parent


def channel_path(workdir: Path, project_id: str) -> Path:
    """返回 <workdir>/channels/<project_id>.jsonl 路径。"""
    return Path(workdir).resolve() / "channels" / f"{project_id}.jsonl"


def project_id_from_workdir(workdir: Path) -> str:
    """workdir basename 作为 project_id（与现有 EXCHANGE 镜像逻辑一致）。"""
    return Path(workdir).resolve().name


# ── 镜像条件（与 log_exchange 一致） ────────────────────────────────

def should_mirror_to_workbench(workdir: Path) -> bool:
    """workdir 是「项目方」目录时镜像到协作平台 channels/（即 workdir 不在工作台子树内）。

    逻辑与 log_exchange 镜像一致：workdir == ROOT 或 workdir 在 ROOT 子树内 → 不镜像。
    """
    try:
        wb_root = _resolve_workbench_root()
        wd = Path(workdir).resolve()
        return not (wd == wb_root or wd.is_relative_to(wb_root))
    except Exception:
        return False


# ── 写入 ────────────────────────────────────────────────────────────

def _append_event(path: Path, event: Event) -> None:
    """追加一行 JSON 到 channel 文件。容错：目录不存在则创建。"""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as f:
            f.write(event.to_jsonl() + "\n")
    except Exception as e:
        # Event 写入失败不应阻塞主流程；打印到 stderr
        import sys
        print(f"[warn] Event 写入失败: {path}: {e}", file=sys.stderr)


def emit(
    workdir: Path | str,
    *,
    event_type: str,
    agent_id: str = "workbench",
    role: str = "orchestrator",
    model_id: str = "",
    message: str = "",
    task_id: str = "",
    project_id: Optional[str] = None,
    status: str = "ok",
    artifacts: Optional[List[str]] = None,
    requires_action: bool = False,
    parent_event_id: Optional[str] = None,
    extra: Optional[Dict[str, Any]] = None,
) -> Event:
    """构造 Event 并 append 到 channels/<project_id>.jsonl；按镜像条件镜像到协作平台 channels/。

    返回构造的 Event（即使写入失败也返回，方便调用方继续使用）。
    """
    wd = Path(workdir).resolve()
    pid = project_id or project_id_from_workdir(wd)
    event = Event(
        event_id=str(uuid.uuid4()),
        task_id=task_id or f"adhoc-{datetime.now().strftime('%Y%m%d%H%M%S')}",
        project_id=pid,
        agent_id=agent_id,
        role=role,
        model_id=model_id,
        event_type=event_type,
        status=status,
        timestamp=datetime.now().astimezone().isoformat(timespec="seconds"),
        message=message,
        artifacts=artifacts or [],
        requires_action=requires_action,
        parent_event_id=parent_event_id,
        extra=extra or {},
    )
    # 1) 项目方 channel
    _append_event(channel_path(wd, pid), event)
    # 2) 镜像到协作平台 channel（按与 log_exchange 一致的条件）
    if should_mirror_to_workbench(wd):
        wb_root = _resolve_workbench_root()
        # 协作平台 channel 路径：channels/<project_id>.jsonl（不带 mirror 标记，因为是 JSONL 不能用文件名后缀区分）
        # 同一 event_id 在镜像里以相同内容再写一行；调用方读 channel 时按 event_id 去重
        mirror_path = wb_root / "channels" / f"{pid}.jsonl"
        _append_event(mirror_path, event)
    return event


# ── 读取 ────────────────────────────────────────────────────────────

def read_channel(workdir: Path | str, project_id: str, *, since: Optional[str] = None) -> List[Event]:
    """读 channel 所有事件（行）。since 为 ISO8601 字符串时只返回 timestamp >= since 的事件。"""
    p = channel_path(Path(workdir), project_id)
    if not p.exists():
        return []
    out: List[Event] = []
    try:
        with p.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    ev = Event.from_jsonl(line)
                except Exception:
                    continue
                if since and ev.timestamp < since:
                    continue
                out.append(ev)
    except Exception:
        return out
    return out


def filter_events(events: List[Event], *, event_type: Optional[str] = None,
                  agent_id: Optional[str] = None, status: Optional[str] = None) -> List[Event]:
    """按字段过滤事件列表。"""
    out = []
    for e in events:
        if event_type and e.event_type != event_type:
            continue
        if agent_id and e.agent_id != agent_id:
            continue
        if status and e.status != status:
            continue
        out.append(e)
    return out
