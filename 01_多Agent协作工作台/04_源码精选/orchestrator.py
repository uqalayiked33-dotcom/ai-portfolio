"""Orchestrator（Phase 5）—— 内部名，对用户显示 "HR Agent"。

职责（用户要求：事件驱动，非默认守护进程，按需启动）：
1. 队列调度：按 priority 排队 pending 卡，逐张派发
2. 卡→流水线转译：Task Card → task.json（cmd_run 兼容格式）
3. 事件响应：处理 blocked/approval_required 事件（Trust Mode 需批准时）
4. 依赖检查：dependencies 未完成的卡不派发
5. 心跳与状态：orchestrate 一轮后输出摘要

不做：
- 常驻守护（用户明确要求非 daemon）
- 自动批准（approval 由人工决定；autonomous 模式才放行）
- 跨机器协调

启动方式：
  workbench.py orchestrate          # 单轮：处理队列 + 输出摘要
  workbench.py orchestrate --loop   # 循环（显式要求才循环）
  workbench.py orchestrate --card t-20260828-001   # 指定单卡
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

import taskcard as _tc
import event as _evt
import router as _router


def _root() -> Path:
    return Path(__file__).resolve().parent


# ── 队列排序 ────────────────────────────────────────────────────────

def pending_queue() -> List[_tc.TaskCard]:
    """待办卡按 (priority, created_at) 排序。"""
    cards = _tc.list_tasks(status="pending")
    cards.sort(key=lambda c: (c.priority, c.created_at))
    return cards


def deps_ready(card: _tc.TaskCard) -> bool:
    """依赖的卡是否全 done。"""
    for dep in card.dependencies:
        d = _tc.load_task(dep)
        if d is None or d.status != "done":
            return False
    return True


# ── 卡 → task.json 转译 ────────────────────────────────────────────

def card_to_task_spec(card: _tc.TaskCard) -> dict:
    """Task Card 转 cmd_run 兼容的 task spec。

    instruction 来源（缺一不可的组合策略）：
    - 卡的 title 作为主指令
    - notes 作为补充说明
    - acceptance 作为验收标准注入
    """
    parts = [card.title]
    if card.notes:
        parts.append(f"补充说明：{card.notes}")
    if card.acceptance:
        acc = "\n".join(f"- {a}" for a in card.acceptance)
        parts.append(f"验收标准（完成后逐条自检）：\n{acc}")
    if card.context_refs:
        refs = "\n".join(f"- {r}" for r in card.context_refs)
        parts.append(f"参考上下文：\n{refs}")

    stages = []
    # 角色顺序：planner → coder → reviewer（若卡有要求）
    order = ["planner", "coder", "reviewer", "hr"]
    for role in order:
        if role in card.roles_needed:
            st = {"role": role, "instruction": "\n\n".join(parts)}
            # verify_cmd 从 acceptance 提取 shell 命令型验收
            if role == "reviewer" and card.acceptance:
                st["verify_cmd"] = None  # 客观验证放 verify 阶段
            stages.append(st)
    # 卡里有但不在 order 的角色
    for role in card.roles_needed:
        if role not in order:
            stages.append({"role": role, "instruction": "\n\n".join(parts)})

    return {
        "name": f"[{card.task_id}] {card.title}",
        "workdir": card.workdir,
        "max_retries": 1,
        "stages": stages,
    }


# ── 事件响应：blocked / approval_required ──────────────────────────

def pending_approvals(project: Optional[str] = None) -> List:
    """扫所有 channel 找 requires_action=True 且未处理的事件。"""
    out = []
    for ch_file in sorted((_root() / "channels").glob("*.jsonl")):
        pid = ch_file.stem
        if project and pid != project:
            continue
        for line in ch_file.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                d = json.loads(line)
            except Exception:
                continue
            if d.get("requires_action") and d.get("event_type") in ("blocked", "approval_required"):
                out.append(d)
    return out


# ── 单轮调度 ────────────────────────────────────────────────────────

def orchestrate_one(card: _tc.TaskCard, timeout: int = 900, no_route: bool = False) -> bool:
    """派发一张卡（调 workbench.py run）。返回是否成功。"""
    spec = card_to_task_spec(card)
    spec_path = _root() / "tasks" / f"{card.task_id}.spec.json"
    spec_path.parent.mkdir(parents=True, exist_ok=True)
    spec_path.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")

    cmd = [sys.executable, str(_root() / "workbench.py"), "run", str(spec_path),
           "--timeout", str(timeout)]
    if no_route:
        cmd.append("--no-route")
    print(f"🎬 派发 {card.task_id}: {' '.join(cmd[1:])}")
    card.mark("running")
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=False, timeout=timeout * len(spec["stages"]) + 60)
    ok = r.returncode == 0
    dt = time.time() - t0
    # 卡状态由 cmd_run 收尾时已 mark（done/failed）；这里只兜底
    fresh = _tc.load_task(card.task_id)
    if fresh and fresh.status == "running":
        fresh.mark("done" if ok else "failed")
    print(f"{'✓' if ok else '✗'} {card.task_id} 完成（{dt:.0f}s）")
    return ok


def orchestrate_round(timeout: int = 900, no_route: bool = False,
                      limit: int = 5) -> dict:
    """单轮调度：处理 pending 队列（限 limit 张）。"""
    queue = pending_queue()
    stats = {"queued": len(queue), "dispatched": 0, "ok": 0, "failed": 0,
             "skipped_deps": 0, "approvals_pending": 0}
    # 待批准事件
    approvals = pending_approvals()
    stats["approvals_pending"] = len(approvals)
    for card in queue[:limit]:
        if not deps_ready(card):
            print(f"⏸ {card.task_id} 依赖未就绪，跳过（deps: {card.dependencies}）")
            stats["skipped_deps"] += 1
            continue
        ok = orchestrate_one(card, timeout=timeout, no_route=no_route)
        stats["dispatched"] += 1
        if ok:
            stats["ok"] += 1
        else:
            stats["failed"] += 1
    return stats


# ── 主入口（CLI 包装） ─────────────────────────────────────────────

def summary(stats: dict) -> str:
    lines = [
        f"队列: {stats['queued']} 张待办",
        f"派发: {stats['dispatched']}（✓{stats['ok']} / ✗{stats['failed']}）",
        f"依赖未就绪跳过: {stats['skipped_deps']}",
        f"待人工批准事件: {stats['approvals_pending']}",
    ]
    return "\n".join(lines)
