"""Task Card + Permission / Trust Mode（Phase 4）。

Task Card：任务的统一载体（JSON 文件，含上下文、产物、依赖、权限）。
Trust Mode：Safe / Developer / Autonomous 三档信任模式控制权限。

设计原则（用户要求：简单优先，个人用）：
- Task Card 就是一个 JSON 文件 tasks/<task_id>.json，不搞数据库
- Trust Mode 存 config.json，一个全局值 + 每任务可覆盖
- Safe：只读；所有写操作 requires_action=true（等人工批准）
- Developer：默认允许工作区内写；跨目录写/删除需批准
- Autonomous：工作区+允许列表内全放行；仅系统级危险操作需批准

任务 ID 格式：t-YYYYMMDD-NNN（当天序号）
"""

from __future__ import annotations

import json
import re
import subprocess
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

# ── Trust Mode 常量 ─────────────────────────────────────────────────

TRUST_SAFE = "safe"
TRUST_DEVELOPER = "developer"
TRUST_AUTONOMOUS = "autonomous"
ALL_TRUST_MODES = (TRUST_SAFE, TRUST_DEVELOPER, TRUST_AUTONOMOUS)

# 权限操作类型
PERM_READ = "read"
PERM_WRITE = "write"
PERM_DELETE = "delete"
PERM_NETWORK = "network"
PERM_SHELL = "shell"


def _root() -> Path:
    return Path(__file__).resolve().parent


def config_path() -> Path:
    return _root() / "config.json"


def tasks_dir() -> Path:
    return _root() / "tasks"


def load_config() -> dict:
    p = config_path()
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}


def get_trust_mode() -> str:
    """全局 trust mode（默认 developer：个人开发机合理默认）。"""
    return load_config().get("trust_mode", TRUST_DEVELOPER)


def set_trust_mode(mode: str) -> None:
    if mode not in ALL_TRUST_MODES:
        raise ValueError(f"trust mode 必须是 {ALL_TRUST_MODES} 之一")
    cfg = load_config()
    cfg["trust_mode"] = mode
    config_path().write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")


# ── Task Card ────────────────────────────────────────────────────────

@dataclass
class TaskCard:
    task_id: str
    title: str
    project_id: str            # 项目 ID（workdir basename）
    workdir: str               # 绝对路径
    roles_needed: List[str]    # ["coder", "reviewer", ...]
    status: str = "pending"    # pending/assigned/running/blocked/done/failed
    priority: int = 5          # 1 最高
    created_at: str = ""
    updated_at: str = ""
    deadline: str = ""         # ISO 日期（可选）
    context_refs: List[str] = field(default_factory=list)   # 相对路径列表
    dependencies: List[str] = field(default_factory=list)   # 依赖的 task_id
    artifacts: List[str] = field(default_factory=list)      # 产出物路径
    acceptance: List[str] = field(default_factory=list)     # 验收标准
    trust_mode: str = ""       # 空=用全局
    notes: str = ""
    # 运行时状态（不持久化到 card，由 event channel 记录）
    assignees: Dict[str, str] = field(default_factory=dict)  # role → model_id

    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.now().astimezone().isoformat(timespec="seconds")
        self.updated_at = datetime.now().astimezone().isoformat(timespec="seconds")

    def to_dict(self) -> dict:
        return asdict(self)

    @staticmethod
    def from_dict(d: dict) -> "TaskCard":
        return TaskCard(**d)

    def path(self) -> Path:
        return tasks_dir() / f"{self.task_id}.json"

    def save(self) -> None:
        self.updated_at = datetime.now().astimezone().isoformat(timespec="seconds")
        p = self.path()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(self.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")

    # ── 生命周期 ──
    def mark(self, status: str) -> None:
        self.status = status
        self.save()


def new_task_id() -> str:
    """生成 t-YYYYMMDD-NNN 格式 ID（当天序号）。"""
    today = datetime.now().strftime("%Y%m%d")
    tdir = tasks_dir()
    n = 1
    if tdir.exists():
        existing = [f.stem for f in tdir.glob(f"t-{today}-*.json")]
        nums = []
        for stem in existing:
            m = re.match(rf"t-{today}-(\d+)$", stem)
            if m:
                nums.append(int(m.group(1)))
        if nums:
            n = max(nums) + 1
    return f"t-{today}-{n:03d}"


def create_task(title: str, workdir: str, roles: List[str],
                acceptance: Optional[List[str]] = None,
                priority: int = 5, deadline: str = "",
                trust_mode: str = "",
                dependencies: Optional[List[str]] = None,
                notes: str = "",
                context_refs: Optional[List[str]] = None) -> TaskCard:
    """创建 Task Card 并落盘。"""
    wd = Path(workdir).resolve()
    card = TaskCard(
        task_id=new_task_id(),
        title=title,
        project_id=wd.name,
        workdir=str(wd),
        roles_needed=roles,
        acceptance=acceptance or [],
        priority=priority,
        deadline=deadline,
        trust_mode=trust_mode,
        dependencies=dependencies or [],
        notes=notes,
        context_refs=context_refs or [],
    )
    card.save()
    return card


def load_task(task_id: str) -> Optional[TaskCard]:
    p = tasks_dir() / f"{task_id}.json"
    if not p.exists():
        return None
    try:
        return TaskCard.from_dict(json.loads(p.read_text(encoding="utf-8")))
    except Exception:
        return None


def list_tasks(status: Optional[str] = None) -> List[TaskCard]:
    out = []
    if not tasks_dir().exists():
        return out
    for f in sorted(tasks_dir().glob("t-*.json")):
        try:
            c = TaskCard.from_dict(json.loads(f.read_text(encoding="utf-8")))
            if status is None or c.status == status:
                out.append(c)
        except Exception:
            continue
    return out


# ── Permission 判定 ────────────────────────────────────────────────

@dataclass
class PermDecision:
    allowed: bool
    requires_action: bool   # true = 需要人工批准
    reason: str


# 允许的写根列表（从环境变量读，与 workbench.py cmd_run 一致）
def _allow_roots() -> List[Path]:
    import os
    roots = [Path(_root()).resolve()]  # 工作台根始终允许
    for a in os.environ.get("WORKBENCH_ALLOW_ROOTS", "").split(":"):
        if a:
            roots.append(Path(a).resolve())
    return roots


def check_permission(perm: str, target: str = "", trust_mode: str = "") -> PermDecision:
    """权限判定。target 是文件/目录路径（read/write/delete 时用）。"""
    mode = trust_mode or get_trust_mode()
    if mode == TRUST_AUTONOMOUS:
        # 全放行（工作区 + 允许列表内）；系统级危险操作仍需批准
        if perm in (PERM_DELETE, PERM_SHELL):
            # 删除与 shell 在 Autonomous 仍需批准（防误删）
            return PermDecision(False, True, f"autonomous 模式下 {perm} 仍需人工批准")
        return PermDecision(True, False, "autonomous mode")
    elif mode == TRUST_DEVELOPER:
        if perm == PERM_READ:
            return PermDecision(True, False, "developer: read allowed")
        if perm == PERM_WRITE:
            t = Path(target).resolve() if target else None
            if t is None:
                return PermDecision(False, True, "developer: write 无目标路径，需批准")
            for r in _allow_roots():
                if t == r or r in t.parents or (r == t):
                    return PermDecision(True, False, f"developer: {t} 在允许根内")
            return PermDecision(False, True, f"developer: {t} 越出允许根，需批准")
        if perm == PERM_DELETE:
            return PermDecision(False, True, "developer: delete 需批准")
        if perm in (PERM_NETWORK, PERM_SHELL):
            return PermDecision(True, False, f"developer: {perm} allowed")
    else:  # safe
        if perm == PERM_READ:
            return PermDecision(True, False, "safe: read allowed")
        return PermDecision(False, True, f"safe mode: {perm} 需人工批准")
    return PermDecision(False, True, f"未知模式/操作组合: {mode}/{perm}")


# ── CLI 入口辅助 ────────────────────────────────────────────────────

def summary_line(c: TaskCard) -> str:
    trust = c.trust_mode or get_trust_mode()
    deps = f" deps={len(c.dependencies)}" if c.dependencies else ""
    return (f"{c.task_id}  [{c.status:<8}] p{c.priority} {c.title[:40]:<42}"
            f" trust={trust}{deps}  {c.project_id}")
