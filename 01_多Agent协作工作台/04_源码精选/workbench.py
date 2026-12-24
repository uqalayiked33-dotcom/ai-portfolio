#!/usr/bin/env python3
"""多 Agent 协作工作台：花名册 + DIY岗位 + 流水线编排 + 可视化看板。

worker 后端（positions.json 里按前缀路由）：
  "opencode/<model>"  → opencode CLI
  "hermes" 或 "hermes:<model>"  → hermes CLI（跨工具交叉验证）

命令：
  roster           扫描本机 agent 与模型，生成/更新 roster.json 花名册
  hr "<任务描述>"  人事顾问根据花名册+实测历史推荐岗位人选（--apply 保存）
  bench            对候选模型做同题实测，为角色分配提供客观依据
  plan "<目标>"    调 planner 生成计划，写入 context/PLAN.md
  run <task.json>  执行 编码→审查→返工 流水线（--no-route 禁用动态路由）
  status           生成可视化看板 state/dashboard.html（节点图+花名册+时间线）
  event            读单项目 channels/<project>.jsonl（tail/watch）
  health           Model Registry + Health（list/check/sync/mark/init）
  route            动态路由决策（explain / --apply 写回 positions.json）
  task             Task Card 管理（list/show/create/scan）
  trust            Trust Mode 查看/设置（safe/developer/autonomous）
  orchestrate      Orchestrator/HR Agent 调度（--card 单卡 / 队列 / --loop）
  bus              Event Bus 跨项目聚合（tail / stats）
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

# Event Schema（Phase 1）—— 见 workbench/event.py
import event as _evt
from event import (
    EVT_TASK_CREATED, EVT_TASK_ASSIGNED, EVT_TASK_STARTED, EVT_PROGRESS_UPDATE,
    EVT_BLOCKED, EVT_APPROVAL_REQUIRED, EVT_TASK_COMPLETED, EVT_TASK_FAILED,
)
# Event 模块私有 API（用下划线访问，不 from import 防止名字冲突）
_emit_event = _evt.emit
_read_events = _evt.read_channel
_filter_events = _evt.filter_events
_channel_path = _evt.channel_path
_should_mirror = _evt.should_mirror_to_workbench

# Model Registry + Health（Phase 2）—— 见 workbench/models.py
import models as _models
from models import (
    STATUS_HEALTHY, STATUS_RATE_LIMITED, STATUS_UNAVAILABLE, STATUS_DEPRECATED,
    ALL_STATUS as _HEALTH_ALL_STATUS,
)

# Dynamic Router（Phase 3）—— 见 workbench/router.py
import router as _router

# Task Card + Trust Mode（Phase 4）—— 见 workbench/taskcard.py
import taskcard as _tc

# Orchestrator / HR Agent（Phase 5）—— 见 workbench/orchestrator.py
import orchestrator as _orch

# Event Bus（Phase 6）—— 见 workbench/bus.py
import bus as _bus

ROOT = Path(__file__).resolve().parent
STATE = ROOT / "state"
ROLES = ROOT / "roles"
CONTEXT = ROOT / "context"

FREE_MODELS = [
    "opencode/x-preview-f-free",
    "opencode/hy3-free",
    "opencode/mimo-v2.5-free",
    "opencode/nemotron-3-ultra-free",
    "opencode/nemotron-3.5-lightning-free",
    "hermes",
]

CHEAP_PAID = [
    "zhipuai/glm-4.7-flash",
    "deepseek/deepseek-v4-flash",
]

MODELS = {
    "planner": "opencode/nemotron-3-ultra-free",
    "coder": "opencode/x-preview-f-free",
    "reviewer": "hermes",
}

ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


def find_dsh_bin():
    env = os.environ.get("DSH_BIN")
    if env:
        return env
    cand = Path("/Applications/DSH Desktop.app/Contents/Resources/app/node_modules/@deepseek-ai/dsh/lib/bin.js")
    return str(cand) if cand.exists() else None


def find_codebuddy_bin():
    env = os.environ.get("CODEBUDDY_BIN")
    if env:
        return env
    cand = Path("/Applications/WorkBuddy.app/Contents/Resources/app.asar.unpacked/cli/bin/codebuddy")
    return str(cand) if cand.exists() else None


DEFAULT_WORKBUDDY_MODEL = "hy3"


def worker(prompt: str, backend: str, cwd: Path | None = None, timeout: int = 900):
    if backend.startswith("hermes"):
        cmd = ["hermes"]
        if ":" in backend:
            cmd += ["-m", backend.split(":", 1)[1]]
        cmd += ["-z", prompt]
    elif backend == "dsh" or backend.startswith("dsh:"):
        dsh_bin = find_dsh_bin()
        if not dsh_bin:
            raise RuntimeError("未找到 DSH CLI（DSH Desktop.app 未安装或 DSH_BIN 未设置）")
        profile = backend.split(":", 1)[1] if ":" in backend else "headless"
        # --expose-internals：DSH headless profile 的 HMR 服务要求该 Node 标志（同桌面 app 启动参数）
        cmd = ["node", "--expose-internals", dsh_bin, "--profile", profile, prompt]
    elif backend == "workbuddy" or backend.startswith("workbuddy:"):
        cb = find_codebuddy_bin()
        if not cb:
            raise RuntimeError("未找到 CodeBuddy CLI（WorkBuddy.app 未安装或 CODEBUDDY_BIN 未设置）")
        model = backend.split(":", 1)[1] if ":" in backend else DEFAULT_WORKBUDDY_MODEL
        cmd = [cb, "-p", "--permission-mode", "bypassPermissions", "--model", model, prompt]
    else:
        cmd = ["opencode", "run", "--auto", "-m", backend, prompt]
    t0 = time.time()
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd, timeout=timeout)
        out, err, rc = r.stdout, r.stderr, r.returncode
    except subprocess.TimeoutExpired:
        out, err, rc = "", f"TIMEOUT after {timeout}s", 124
    return ANSI.sub("", out).strip(), ANSI.sub("", err).strip(), rc, time.time() - t0


def role_prompt(role: str) -> str:
    return (ROLES / f"{role}.md").read_text(encoding="utf-8")


def save_transcript(name: str, content: str, meta: dict | None = None) -> Path:
    STATE.mkdir(exist_ok=True)
    p = STATE / f"{datetime.now():%m%d-%H%M%S}_{name}.md"
    head = ""
    if meta:
        lines = [f"{k}: {v}" for k, v in meta.items()]
        head = "---\n" + "\n".join(lines) + "\n---\n\n"
    p.write_text(head + content, encoding="utf-8")
    return p


def log_exchange(workdir, role, backend, instruction, reply, rc):
    """把一次 stage 的「用户指令 ↔ agent 回复」追加到项目内 comms/EXCHANGE.md，
    并镜像一份到协作平台 comms/EXCHANGE.md（若 workdir != 工作台根）。

    这是按项目隔离的共享交换日志：同一项目下的 opencode/workbuddy/dsh/hermes 都把往来写到这里，
    各 agent 开工前读其最新段即可对齐，无需人工粘贴。镜像到工作台是为了让 DSH 协作平台工作区
    之外的入口（其他 agent CLI 调 workbench.py 流水线时）也能被协作平台 comms 抓取到。"""
    try:
        wd = Path(workdir).resolve()
        ts = datetime.now().strftime("%Y-%m-%d %H:%M")
        block = (
            f"\n## [{ts}] agent={backend} stage={role}\n"
            f"### 指令（user 侧）\n{instruction.strip()}\n\n"
            f"### 回复（agent 侧, rc={rc}）\n{(reply or '').strip()}\n"
        )
        # 1) 项目本地的 comms/EXCHANGE.md（按项目隔离）
        exch = wd / "comms" / "EXCHANGE.md"
        exch.parent.mkdir(parents=True, exist_ok=True)
        with exch.open("a", encoding="utf-8") as f:
            f.write(block)
        # 2) 镜像到协作平台 comms/EXCHANGE.md（仅当 workdir 是「项目方」目录，不是工作台自身也不是工作台子目录）
        try:
            wb_exch = ROOT / "comms" / "EXCHANGE.md"
            # ROOT = ~/Desktop/协作平台/workbench；项目方（乐训等）位于 ~/Desktop/乐训，
            # 是 ROOT 的兄弟（不是子目录）；协作平台自身目录是 ROOT 本身或其子目录。
            if not (wd == ROOT.resolve() or wd.is_relative_to(ROOT.resolve())):
                mirror_block = (
                    f"\n## [{ts}] agent={backend} stage={role} (mirror from workdir={wd})\n"
                    f"### 指令（user 侧）\n{instruction.strip()}\n\n"
                    f"### 回复（agent 侧, rc={rc}）\n{(reply or '').strip()}\n"
                )
                with wb_exch.open("a", encoding="utf-8") as f:
                    f.write(mirror_block)
        except Exception as me:
            print(f"[warn] 工作台 EXCHANGE 镜像失败: {me}", file=sys.stderr)
    except Exception as e:
        print(f"[warn] EXCHANGE 写入失败: {e}", file=sys.stderr)


def read(path: Path, limit: int = 8000) -> str:
    if not path.exists():
        return "(不存在)"
    t = path.read_text(encoding="utf-8")
    return t[:limit] + ("\n...[截断]" if len(t) > limit else "")


def load_routing() -> dict:
    cfg = ROOT / "routing.json"
    models = dict(MODELS)
    if cfg.exists():
        models.update(json.loads(cfg.read_text(encoding="utf-8")))
    return models


def load_positions() -> dict:
    pf = ROOT / "positions.json"
    if pf.exists():
        data = json.loads(pf.read_text(encoding="utf-8"))
        return {p["id"]: p for p in data["positions"]}
    models = load_routing()
    return {
        rid: {"id": rid, "name": ROLE_DESC[rid][0], "icon": "•", "desc": ROLE_DESC[rid][1],
              "prompt": f"roles/{rid}.md", "backend": models.get(rid, MODELS[rid])}
        for rid in ("planner", "coder", "reviewer")
    }


def save_positions(pos_map: dict):
    pf = ROOT / "positions.json"
    data = {"positions": list(pos_map.values())}
    pf.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def cmd_bench(args):
    rf = ROOT / "roster.json"
    if rf.exists():
        candidates = json.loads(rf.read_text(encoding="utf-8")).get(
            "bench_candidates", list(FREE_MODELS) + CHEAP_PAID)
    else:
        candidates = list(FREE_MODELS) + CHEAP_PAID
    if not args.include_paid:
        candidates = [c for c in candidates if "free" in c or c == "hermes"]
    task = (
        "用Python写一个函数 is_palindrome(s)，忽略大小写、空格和标点判断回文，"
        "并给出3行assert测试。直接输出代码块，不要任何解释。"
    )
    results = {}

    def probe(m):
        out, _, rc, dt = worker(task, m, timeout=args.timeout)
        return m, {"sec": round(dt, 1), "rc": rc, "len": len(out), "out": out}

    print(f"同题实测 {len(candidates)} 个模型（并行），超时 {args.timeout}s ...\n")
    with ThreadPoolExecutor(max_workers=len(candidates)) as ex:
        futs = [ex.submit(probe, m) for m in candidates]
        for f in as_completed(futs):
            m, info = f.result()
            results[m] = info
            flag = "OK " if info["rc"] == 0 else "ERR"
            print(f"[{flag}] {m:<42} {info['sec']:>6}s  输出{info['len']}字")

    save_transcript("bench", "\n\n".join(
        f"# {m}\n耗时 {i['sec']}s rc={i['rc']}\n\n{i['out']}" for m, i in results.items()))
    print("\n完整输出已存 state/*_bench.md，据此把强模型填入 routing.json 的 planner/reviewer 槽位")


def cmd_plan(args):
    positions = load_positions()
    pos = positions["planner"]
    prompt = (
        f"{Path(pos['prompt']).read_text(encoding='utf-8')}\n\n---\n# 需求\n{args.goal}\n\n"
        f"# 现有约束（必须遵守）\n{read(CONTEXT / 'PLAN.md')}"
    )
    print(f"planner({pos['backend']}) 规划中 ...")
    out, err, rc, dt = worker(prompt, pos["backend"], timeout=args.timeout)
    if rc != 0:
        sys.exit(f"规划失败: {err[-500:]}")
    save_transcript("plan_raw", out, {"role": "planner", "backend": pos["backend"], "sec": f"{dt:.0f}", "rc": rc})
    old = (CONTEXT / "PLAN.md").read_text(encoding="utf-8").split("## 决策记录")[0]
    new_text = old.rstrip() + "\n\n---\n\n# 最新计划\n\n" + out
    tmp = CONTEXT / ".PLAN.md.tmp"
    tmp.write_text(new_text, encoding="utf-8")
    os.replace(tmp, CONTEXT / "PLAN.md")
    print(f"完成，耗时 {dt:.0f}s。计划已写入 context/PLAN.md，原文在 state/")


def run_stage(pos: dict, instruction: str, cwd: Path, timeout: int, task_id: str = ""):
    backend = pos.get("_backend_override") or pos["backend"]
    ctx = (
        f"{Path(pos['prompt']).read_text(encoding='utf-8')}\n\n---\n# 项目约束与计划\n{read(ROOT / 'AGENTS.md')}\n\n{read(CONTEXT / 'PLAN.md')}"
        f"\n\n---\n# 环境锚点\n- 你的工作目录（一切交付物必须创建在此目录内）: {cwd.resolve()}"
    )
    prompt = f"{ctx}\n\n---\n# 本次指令（工作目录即当前目录）\n{instruction}"
    print(f"▶ [{pos['name']}] {backend} 开始 ...")
    # Phase 1: 发 task_started 事件（在 worker 前）
    _emit_event(
        cwd,
        event_type=EVT_TASK_STARTED,
        task_id=task_id,
        agent_id=backend.split("/")[0].split(":")[0],
        role=pos["id"],
        model_id=backend,
        message=f"[{pos['name']}] {backend} 开始",
        status="running",
        extra={"timeout": timeout, "instruction_len": len(instruction)},
    )
    out, err, rc, dt = "", "", -1, 0.0
    exception_msg = ""
    try:
        out, err, rc, dt = worker(prompt, backend, cwd=cwd, timeout=timeout)
    except Exception as e:
        exception_msg = f"{type(e).__name__}: {e}"
        rc = -1
    finally:
        # Phase 1: 无论如何保证发收尾事件（task_completed / task_failed）
        if rc == 0:
            tag = "OK"
            evt_type = EVT_TASK_COMPLETED
            evt_status = "ok"
        else:
            tag = f"rc={rc}" if exception_msg == "" else exception_msg[:60]
            evt_type = EVT_TASK_FAILED
            evt_status = "error"
        print(f"◀ [{pos['name']}] {tag} 耗时 {dt:.0f}s")
        try:
            save_transcript(pos["id"], f"# instruction\n{instruction}\n\n# output\n{out or err or exception_msg}",
                            {"role": pos["id"], "backend": backend, "sec": f"{dt:.0f}", "rc": rc})
            log_exchange(cwd, pos["id"], backend, instruction, out or err or exception_msg, rc)
        except Exception as e2:
            print(f"[warn] transcript/exchange 写入失败: {e2}", file=sys.stderr)
        # Phase 2: 被动写入 model health（成功升/失败降）
        try:
            if rc == 0:
                _models.record_success(backend, int(dt * 1000))
            else:
                _models.record_failure(backend, f"rc={rc}", (err or "") + " " + exception_msg)
        except Exception as e3:
            print(f"[warn] health 写入失败: {e3}", file=sys.stderr)
        _emit_event(
            cwd,
            event_type=evt_type,
            task_id=task_id,
            agent_id=backend.split("/")[0].split(":")[0],
            role=pos["id"],
            model_id=backend,
            message=f"[{pos['name']}] {tag} 耗时 {dt:.0f}s",
            status=evt_status,
            extra={"rc": rc, "latency_sec": round(dt, 1), "out_len": len(out or ""), "exception": exception_msg[:200]},
        )
    if exception_msg:
        # 抛回去让 cmd_run 决定是否中止流水线
        raise RuntimeError(exception_msg)
    return out or err, rc


def parse_verdict(text: str):
    m = re.findall(r"^VERDICT:\s*(PASS|REJECT)\s*$", text, re.I | re.M)
    return m[-1].upper() if m else None


def validate_task(spec, positions):
    """启动前校验任务 JSON 结构，缺字段或岗位不合法时给出中文错误并退出。"""
    if not isinstance(spec, dict):
        sys.exit(f"任务文件错误：顶层必须是 JSON 对象，实际为 {type(spec).__name__}")
    stages = spec.get("stages")
    if not isinstance(stages, list) or not stages:
        sys.exit("任务文件错误：缺少必填字段 stages（非空数组），无法执行流水线")
    for i, stage in enumerate(stages, 1):
        if not isinstance(stage, dict):
            sys.exit(f"任务文件错误：stages 第 {i} 项必须是对象")
        role = stage.get("role")
        if not role:
            sys.exit(f"任务文件错误：stages 第 {i} 项缺少必填字段 role")
        if role not in positions:
            sys.exit(f"任务文件错误：stages 第 {i} 项 role={role!r} 不存在，"
                     f"可选岗位: {'/'.join(positions)}（可在 positions.json 自定义）")
        if not stage.get("instruction"):
            sys.exit(f"任务文件错误：stages 第 {i} 项（role={role}）缺少必填字段 instruction")
    return stages


def cmd_run(args):
    spec = json.loads(Path(args.taskfile).read_text(encoding="utf-8"))
    positions = load_positions()
    stages = validate_task(spec, positions)
    raw_workdir = spec.get("workdir", "demo-output")
    cwd = (ROOT / raw_workdir).resolve()
    allow = [Path(a).resolve() for a in os.environ.get("WORKBENCH_ALLOW_ROOTS", "").split(":") if a]
    allowed = cwd.is_relative_to(ROOT.resolve()) or any(cwd.is_relative_to(a) for a in allow)
    if not allowed:
        print(
            f"安全错误：workdir {raw_workdir!r} 解析后指向 {cwd}，越出工作台根目录 {ROOT}，且不在 WORKBENCH_ALLOW_ROOTS 允许列表，拒绝执行",
            file=sys.stderr,
        )
        sys.exit(1)
    cwd.mkdir(exist_ok=True)
    anchor = cwd / "AGENTS.md"
    if not anchor.exists():
        anchor.write_text((ROOT / "AGENTS.md").read_text(encoding="utf-8"), encoding="utf-8")
    # Phase 4: 建 Task Card（cmd_run 的每次执行都是一张卡）
    card = _tc.create_task(
        title=spec.get("name", Path(args.taskfile).stem),
        workdir=str(cwd),
        roles=sorted({st["role"] for st in stages}),
        acceptance=[st["verify_cmd"] for st in stages if st.get("verify_cmd")],
        trust_mode=getattr(args, "trust", ""),
    )
    print(f"📋 [card] {card.task_id}  {card.title}")
    card.mark("running")
    # Phase 4: task_created 事件（用卡 ID）
    _emit_event(
        cwd,
        event_type=EVT_TASK_CREATED,
        task_id=card.task_id,
        agent_id="workbench",
        role="orchestrator",
        model_id="",
        message=f"任务卡创建: {card.title}",
        status="pending",
        extra={"roles": card.roles_needed, "acceptance": card.acceptance[:5]},
    )
    # Phase 3: 动态路由（--no-route 走 positions.json 静态默认）
    route_decisions: dict = {}
    if not getattr(args, "no_route", False):
        for st in stages:
            role = st["role"]
            if st.get("backend"):
                continue  # task 里显式指定了 backend，尊重
            rr = _router.route(role)
            if rr.model_id:
                route_decisions[role] = rr
                print(f"🧭 [router] {role} → {rr.model_id} (score={rr.score}"
                      f"{' fallback' if rr.fallback else ''})")
    retries_left = spec.get("max_retries", 2)
    feedback = ""
    t0 = time.time()

    for stage in stages:
        pos = dict(positions[stage["role"]])
        if stage.get("backend"):
            pos["_backend_override"] = stage["backend"]
        elif stage["role"] in route_decisions:
            # Phase 3: 动态路由覆盖静态默认
            pos["_backend_override"] = route_decisions[stage["role"]].model_id
        instruction = stage["instruction"] + (f"\n\n# 上轮审核意见（逐条修复）\n{feedback}" if feedback else "")
        # Phase 4: task_assigned 事件
        _emit_event(
            cwd,
            event_type=EVT_TASK_ASSIGNED,
            task_id=card.task_id,
            agent_id=pos.get("_backend_override", pos["backend"]).split("/")[0].split(":")[0],
            role=stage["role"],
            model_id=pos.get("_backend_override", pos["backend"]),
            message=f"[{stage['role']}] 分配给 {pos.get('_backend_override', pos['backend'])}",
            status="assigned",
        )
        try:
            out, rc = run_stage(pos, instruction, cwd, args.timeout, task_id=card.task_id)
        except RuntimeError as e:
            # Phase 4: worker 异常（run_stage 抛出）→ 卡标 failed + 事件 + 退出
            print(f"✗ {stage['role']} 阶段异常: {e}", file=sys.stderr)
            card.mark("failed")
            _emit_event(
                cwd,
                event_type=EVT_TASK_FAILED,
                task_id=card.task_id,
                agent_id="workbench",
                role="orchestrator",
                model_id="",
                message=f"流水线异常中止: {e}",
                status="error",
            )
            sys.exit(1)

        if stage["role"] != "reviewer":
            if rc != 0:
                # Phase 3: 失败自动重路由（换模型重试一次；--no-route 时直接失败）
                if not getattr(args, "no_route", False) and stage["role"] not in route_decisions:
                    # 静态 backend 失败 → 试路由
                    rr = _router.route(stage["role"])
                    if rr.model_id and rr.model_id != pos.get("_backend_override", positions[stage["role"]]["backend"]):
                        print(f"🧭 [router-retry] {stage['role']} 失败，重路由到 {rr.model_id}")
                        pos["_backend_override"] = rr.model_id
                        out, rc = run_stage(pos, instruction, cwd, args.timeout)
                if rc != 0:
                    print(f"✗ {stage['role']} 阶段执行失败 (rc={rc})，中止流水线", file=sys.stderr)
                    card.mark("failed")
                    _emit_event(
                        cwd,
                        event_type=EVT_TASK_FAILED,
                        task_id=card.task_id,
                        agent_id="workbench",
                        role="orchestrator",
                        model_id="",
                        message=f"流水线中止: {stage['role']} rc={rc}",
                        status="error",
                    )
                    sys.exit(1)
            feedback = ""
            dirty = subprocess.run(
                ["git", "status", "--porcelain"], capture_output=True, text=True, cwd=ROOT
            ).stdout.strip()
            if not dirty:
                print("⚠ 警告：coder 会话未产生任何文件改动，产出可能为空")
            continue

        verdict = parse_verdict(out)
        while verdict == "REJECT" and retries_left > 0:
            retries_left -= 1
            print(f"✗ 审核驳回，返工（剩余机会 {retries_left}）")
            fb = out.split("VERDICT:")[0]
            producers = [s for s in stages if s["role"] != "reviewer"]
            for p in producers:
                pp = dict(positions[p["role"]])
                if p.get("backend"):
                    pp["_backend_override"] = p["backend"]
                run_stage(pp, p["instruction"] + f"\n\n# 审核反馈（逐条修复）\n{fb}", cwd, args.timeout)
            out, _ = run_stage(pos, stage["instruction"], cwd, args.timeout)
            verdict = parse_verdict(out)

        if verify := stage.get("verify_cmd"):
            vr = subprocess.run(verify, shell=True, capture_output=True, text=True, cwd=cwd, timeout=120)
            ok = vr.returncode == 0
            print(f"{'✓' if ok else '✗'} 客观验证: {verify}\n  {(vr.stdout + vr.stderr).strip()[:200]}")

        status = verdict or ("UNKNOWN(未输出判定)" )
        print(f"\n{'='*50}\n结果: {status}   总耗时 {time.time()-t0:.0f}s   工作目录: {cwd}")
        _write_platform_summary(spec, stages, cwd, status, time.time() - t0)
        if verdict != "PASS":
            card.mark("failed")
            _emit_event(
                cwd,
                event_type=EVT_TASK_FAILED,
                task_id=card.task_id,
                agent_id="workbench",
                role="orchestrator",
                model_id="",
                message=f"审核未通过: {status}",
                status="error",
            )
            sys.exit(1)
        card.mark("done")
        _emit_event(
            cwd,
            event_type=EVT_TASK_COMPLETED,
            task_id=card.task_id,
            agent_id="workbench",
            role="orchestrator",
            model_id="",
            message=f"流水线完成: {status}",
            status="ok",
            artifacts=card.artifacts,
        )
        return

    print(f"\n流水线执行完毕（无审核关卡），总耗时 {time.time()-t0:.0f}s")
    # 协作平台 comms 流水线条目（即便 workdir == 工作台根也写）
    _write_platform_summary(spec, stages, cwd, "DONE_NO_REVIEW", time.time() - t0)
    card.mark("done")
    _emit_event(
        cwd,
        event_type=EVT_TASK_COMPLETED,
        task_id=card.task_id,
        agent_id="workbench",
        role="orchestrator",
        model_id="",
        message="流水线完成（无审核关卡）",
        status="ok",
        artifacts=card.artifacts,
    )


def _write_platform_summary(spec, stages, cwd, verdict, elapsed):
    """把整条流水线的总览写到协作平台 comms/EXCHANGE.md（不依赖项目方 EXCHANGE）。
    多个 agent 并行跑时各写各的，自然形成时间序列；DSH 在协作平台工作区可读到。"""
    try:
        wb_exch = ROOT / "comms" / "EXCHANGE.md"
        wb_exch.parent.mkdir(parents=True, exist_ok=True)
        ts = datetime.now().strftime("%Y-%m-%d %H:%M")
        lines = [
            f"\n## [{ts}] agent=workbench stage=pipeline (verdict={verdict}, elapsed={elapsed:.0f}s)",
            f"### task: {spec.get('name', '(未命名)')}",
            f"workdir: {cwd}",
            f"stages: {len(stages)}  ({', '.join(s['role'] + ':' + s.get('backend','?') for s in stages)})",
        ]
        with wb_exch.open("a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    except Exception as e:
        print(f"[warn] 协作平台 EXCHANGE 汇总写入失败: {e}", file=sys.stderr)


SESSION_RE = re.compile(r"^(\d{2})(\d{2})-(\d{2})(\d{2})(\d{2})_(.+)\.md$")
ROLE_DESC = {
    "planner": ("架构规划师", "把需求变成施工图：模块划分、任务拆解、验收标准"),
    "coder": ("实施工程师", "严格按计划实现，最小改动，完成后必须自测"),
    "reviewer": ("审查员", "质量关卡：必须实际运行代码，找问题不夸奖"),
}


def parse_sessions():
    items = []
    for p in sorted(STATE.glob("*.md")):
        m = SESSION_RE.match(p.name)
        if not m:
            continue
        mo, d, h, mi, s, name = m.groups()
        try:
            ts = datetime(datetime.now().year, int(mo), int(d), int(h), int(mi), int(s))
        except ValueError:
            continue
        text = p.read_text(encoding="utf-8")
        meta = {}
        mm = re.match(r"^---\n(.*?)\n---\n", text, re.S)
        if mm:
            for line in mm.group(1).splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip()] = v.strip()
        vm = re.findall(r"^VERDICT:\s*(PASS|REJECT)\s*$", text, re.I | re.M)
        items.append({"ts": ts, "name": name, "meta": meta,
                      "verdict": vm[-1].upper() if vm else None})
    return sorted(items, key=lambda x: x["ts"])


def group_runs(sessions, gap_sec=2400):
    runs, cur, prev = [], [], None
    for it in sessions:
        if prev and (it["ts"] - prev).total_seconds() > gap_sec:
            runs.append(cur)
            cur = []
        cur.append(it)
        prev = it["ts"]
    if cur:
        runs.append(cur)
    return runs


def gen_dashboard(path: Path):
    positions = load_positions()
    roster = load_roster()
    sessions = parse_sessions()
    runs = list(reversed(group_runs(sessions)))

    def last_session(pid):
        for s in reversed(sessions):
            if s["name"] == pid:
                return s
        return None

    flow = [("input", "需求", "INPUT", "📋", 440, 46)]
    for i, pid in enumerate(("planner", "coder", "reviewer")):
        flow.append((pid, positions.get(pid, {}).get("name", pid), pid.upper(),
                     positions.get(pid, {}).get("icon", "•"), 440, 156 + i * 118))
    flow.append(("deliver", "交付物", "DELIVERABLE", "📦", 440, 528))
    hr = positions.get("hr", {"name": "人事顾问", "icon": "🧑‍💼", "backend": "hermes"})
    flow.append(("hr", hr["name"], "HR", hr["icon"], 742, 274))

    nodes_html, details_js = [], []
    for pid, zh, en, icon, x, y in flow:
        if pid in ("input", "deliver"):
            badge = "待命"
            detail = f"<p>流水线{zh}节点。{'' if pid=='input' else '通过客观验证与人工终审后归档。'}</p>"
        else:
            ls = last_session(pid)
            if ls:
                v = ls["verdict"] or "✓完成"
                badge = f"{ls['ts']:%m-%d %H:%M} {v}"
                cls_badge = "b-pass" if ls["verdict"] == "PASS" else ("b-rej" if ls["verdict"] == "REJECT" else "b-idle")
            else:
                badge, cls_badge = "待命", "b-idle"
            p = positions.get(pid, {})
            recent = [s for s in sessions if s["name"] == pid][-3:]
            links = "<br>".join(
                f"<a href='{s['ts'].strftime('%m%d-%H%M%S')}_{s['name']}.md' target='_blank'>"
                f"{s['ts']:%m-%d %H:%M} {s['meta'].get('backend','')} {s['verdict'] or ''}</a>" for s in reversed(recent))
            detail = (f"<p>{p.get('desc','')}</p><p><b>在岗:</b> {p.get('backend','未分配')}</p>"
                      f"<p><b>近期会话:</b><br>{links or '无'}</p>")
        nodes_html.append(
            f'<div class="node" style="left:{x-105}px;top:{y-38}px" onclick="show(\'{pid}\')">'
            f'<span class="num">{flow.index((pid,zh,en,icon,x,y))+1:02d}</span>'
            f'<span class="ic">{icon}</span><div><b>{zh}</b><i>{en}</i></div>'
            f'<span class="badge2 {cls_badge if pid not in ("input","deliver") else "b-idle"}">{badge}</span></div>')
    detail_map = {pid: detail for pid, zh, en, icon, x, y in flow}
    details_json = json.dumps(detail_map, ensure_ascii=False)

    roster_rows = "".join(
        f"<tr><td>{'✅' if a.get('on_path') else '🖥' if a['kind']=='desktop' else '❌'}</td>"
        f"<td>{a['name']}</td><td>{a['kind']}</td>"
        f"<td>{'可脚本化' if a.get('headless') else '人工' if a['kind']=='desktop' else '未知'}</td>"
        f"<td>{a.get('default_model') or (f'{len(a[chr(109)+chr(111)+chr(100)+chr(101)+chr(108)+chr(115)])} 个' if a.get('models') else '-')}</td>"
        f"<td>{a.get('notes','')}</td></tr>"
        for a in roster.get("agents", [])) or "<tr><td colspan=6 class='dim'>花名册为空，先运行 roster 命令</td></tr>"

    run_html = []
    for i, run in enumerate(runs, 1):
        chips = []
        for s in run:
            cls = {"planner": "p", "coder": "c", "reviewer": "r", "hr": "h"}.get(s["name"], "o")
            badge = ""
            if s["verdict"]:
                bcls = "pass" if s["verdict"] == "PASS" else "rej"
                badge = f'<span class="badge {bcls}">{s["verdict"]}</span>'
            tip = f"{s['meta'].get('backend','?')} · {s['meta'].get('sec','?')}s" if s["meta"] else "旧存档"
            chips.append(
                f'<div class="chip {cls}" title="{tip}"><b>{s["name"]}</b>'
                f'<small>{s["ts"]:%H:%M:%S} · {tip}</small>{badge}</div>')
        loop = " <span class='loop'>⟲驳回返工</span> " if any(x["verdict"] == "REJECT" for x in run) else ""
        run_html.append(
            f'<div class="run"><h3>运行 #{len(runs)-i+1} <small>{run[0]["ts"]:%m-%d %H:%M} 起 · {len(run)}个会话</small>{loop}</h3>'
            f'<div class="chips">{"".join(chips)}</div></div>')
    history = "".join(run_html) or "<p class='dim'>暂无会话</p>"

    # Phase 6: 事件流板块（读 bus 聚合，替代纯 transcript 视角）
    try:
        recent_events = _bus.read_all(limit=40)
    except Exception:
        recent_events = []
    evt_rows = []
    for ev in recent_events:
        ts = (ev.get("timestamp") or "")[11:19] or "?"
        et = ev.get("event_type", "?")
        role = ev.get("role", "") or "-"
        agent = (ev.get("agent_id") or "-")
        st = ev.get("status", "")
        st_cls = "ok" if st in ("ok", "done", "assigned") else ("rej" if st in ("error", "failed") else "")
        task = ev.get("task_id") or "-"
        msg = (ev.get("message") or "").replace("<", "&lt;")[:70]
        evt_rows.append(
            f'<tr><td>{ts}</td><td>{ev.get("_channel","")}</td><td>{et}</td>'
            f'<td>{role}</td><td>{agent}</td><td><span class="badge {st_cls}">{st or "-"}</span></td>'
            f'<td class="dim">{task}</td><td>{msg}</td></tr>')
    events_html = ("".join(evt_rows)
                   or "<tr><td colspan=8 class='dim'>暂无事件（跑一次 run 后生成 channels/*.jsonl）</td></tr>")

    # Phase 4/5: 任务卡板块
    try:
        cards = _tc.list_tasks()
    except Exception:
        cards = []
    card_rows = []
    for c in cards[-20:]:
        st_cls = {"done": "pass", "failed": "rej", "running": "", "pending": ""}.get(c.status, "")
        deps = f" deps:{len(c.dependencies)}" if c.dependencies else ""
        card_rows.append(
            f'<tr><td>{c.task_id}</td><td>{c.title[:36]}</td>'
            f'<td><span class="badge {st_cls}">{c.status}</span></td>'
            f'<td>p{c.priority}</td><td>{",".join(c.roles_needed)}</td>'
            f'<td>{c.project_id}</td><td class="dim">{c.trust_mode or "(全局)"}{deps}</td></tr>')
    cards_html = ("".join(card_rows)
                  or "<tr><td colspan=7 class='dim'>暂无任务卡（task create / run 自动建卡）</td></tr>")

    html = f"""<!DOCTYPE html><html lang="zh"><head><meta charset="utf-8"><title>工作台看板</title><style>
body{{font-family:-apple-system,sans-serif;background:#0d0f14;color:#e6e6e6;margin:0;padding:28px}}
h1{{font-size:21px}} h2{{font-size:16px;margin-top:30px;color:#aab}} h3 small{{color:#777;font-weight:normal}}
.canvas{{position:relative;width:880px;height:600px;background:radial-gradient(circle at 30% 20%,#141824,#0d0f14);border:1px solid #232838;border-radius:14px;margin:14px 0;overflow:hidden}}
.node{{position:absolute;width:210px;background:#171b26;border:1px solid #2c3347;border-radius:12px;padding:10px 12px;display:flex;align-items:center;gap:9px;cursor:pointer;transition:border-color .15s}}
.node:hover{{border-color:#5b8af5}}
.node .num{{color:#556;font-size:10px}} .node .ic{{font-size:20px}} .node b{{font-size:14px;display:block}} .node i{{font-size:9px;color:#667;letter-spacing:1px;font-style:normal}}
.badge2{{margin-left:auto;font-size:9px;padding:2px 7px;border-radius:99px;background:#232838;color:#889}}
.b-pass{{background:#1c3325;color:#7ec98f}} .b-rej{{background:#3d2027;color:#f27e8d}}
svg{{position:absolute;inset:0;pointer-events:none}}
.legend{{position:absolute;right:14px;bottom:12px;font-size:11px;color:#889;background:#141721e6;border:1px solid #232838;border-radius:8px;padding:8px 12px}}
.legend span{{display:inline-block;width:26px;height:0;border-top:2px solid #667;margin-right:5px;vertical-align:middle}}
.legend .r{{border-top:2px dashed #f27e5e}} .legend .h{{border-top:2px dashed #5b8af5}}
#detail{{background:#141721;border:1px solid #232838;border-radius:10px;padding:14px 18px;margin:10px 0;font-size:13px;line-height:1.7;min-height:20px}}
#detail a{{color:#7aa2f7}} .grid{{display:flex;gap:12px;flex-wrap:wrap}}
table{{border-collapse:collapse;font-size:12.5px;width:100%}} td,th{{padding:7px 10px;border-bottom:1px solid #1e2331;text-align:left}}
th{{color:#778}} .run{{background:#141721;border:1px solid #232838;border-radius:10px;padding:12px 16px;margin:10px 0}}
.chips{{display:flex;gap:8px;flex-wrap:wrap;margin-top:8px}}
.chip{{border-radius:8px;padding:7px 11px;font-size:12.5px;border-left:3px solid #555;background:#171b26}}
.chip small{{display:block;color:#889;font-size:10.5px;margin-top:2px}}
.chip.p{{border-color:#7aa2f7}} .chip.c{{border-color:#9ece6a}} .chip.r{{border-color:#ff9e64}} .chip.h{{border-color:#5b8af5}}
.badge{{margin-left:6px;padding:1px 8px;border-radius:99px;font-size:10.5px}}
.badge.pass{{background:#1f3a2a;color:#9ece6a}} .badge.rej{{background:#4a2029;color:#f7768e}}
.loop{{color:#ff9e64;font-size:11px}} .dim{{color:#666}}
</style></head><body>
<h1>🤖 多 Agent 工作台</h1>
<p class="dim">生成于 {datetime.now():%Y-%m-%d %H:%M:%S} · <a href="../positions.json">岗位配置</a> · <a href="../roster.json">花名册</a> · <a href="../context/DECISIONS.md">决策记录</a></p>
<h2>组织架构与工作流</h2>
<div class="canvas">
<svg width="880" height="600">
<defs><marker id="ah" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto"><path d="M0,0L6,3L0,6" fill="none" stroke="#667" stroke-width="1.4"/></marker>
<marker id="ahr" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto"><path d="M0,0L6,3L0,6" fill="none" stroke="#f27e5e" stroke-width="1.4"/></marker></defs>
<path d="M440,84 L440,112" stroke="#667" stroke-width="1.6" marker-end="url(#ah)"/>
<path d="M440,194 L440,226" stroke="#667" stroke-width="1.6" marker-end="url(#ah)"/>
<path d="M440,312 L440,344" stroke="#667" stroke-width="1.6" marker-end="url(#ah)"/>
<path d="M440,430 L440,484" stroke="#667" stroke-width="1.6" marker-end="url(#ah)"/>
<path d="M545,412 C660,412 660,294 551,286" stroke="#f27e5e" stroke-width="1.6" stroke-dasharray="6 4" fill="none" marker-end="url(#ahr)"/>
<path d="M637,262 C600,220 560,190 548,168" stroke="#5b8af5" stroke-width="1.2" stroke-dasharray="3 4" fill="none" opacity=".7"/>
<path d="M680,290 C620,290 590,290 551,290" stroke="#5b8af5" stroke-width="1.2" stroke-dasharray="3 4" fill="none" opacity=".7"/>
<path d="M637,318 C600,360 560,390 548,412" stroke="#5b8af5" stroke-width="1.2" stroke-dasharray="3 4" fill="none" opacity=".7"/>
</svg>
{''.join(nodes_html)}
<div class="legend"><div><span></span>数据流</div><div><span class="r"></span>回退流（驳回返工）</div><div><span class="h"></span>HR 建议</div><div style="margin-top:4px;color:#666">● 点击节点查看详情</div></div>
</div>
<div id="detail">点击上方节点查看岗位详情</div>
<h2>花名册（本机全部 agent）</h2>
<table><tr><th></th><th>名称</th><th>类型</th><th>接入方式</th><th>模型</th><th>备注</th></tr>{roster_rows}</table>
<h2>会话历史（新→旧）</h2>
{history}
<h2>近期事件（Event Bus · 机器真实状态源）</h2>
<table><tr><th>时间</th><th>项目</th><th>事件</th><th>角色</th><th>agent</th><th>状态</th><th>任务</th><th>摘要</th></tr>{events_html}</table>
<h2>任务卡（Task Card）</h2>
<table><tr><th>ID</th><th>标题</th><th>状态</th><th>优先级</th><th>角色</th><th>项目</th><th>信任/依赖</th></tr>{cards_html}</table>
<script>
const DETAIL = {details_json};
function show(id){{document.getElementById('detail').innerHTML = DETAIL[id] || '无信息';}}
</script>
</body></html>"""
    path.write_text(html, encoding="utf-8")
    return path


PROBE_AGENTS = ["opencode", "hermes", "claude", "codex", "gemini", "aider", "amp",
                "cursor-agent", "copilot", "qwen", "crush", "kimi", "dsh", "workbuddy"]
DESKTOP_KEYWORDS = ["WorkBuddy", "DSH", "Hermes", "OpenCode", "Claude", "Cursor", "Windsurf", "CodeBuddy"]


def scan_roster():
    import shutil
    agents = []
    for name in PROBE_AGENTS:
        path = shutil.which(name)
        entry = {"name": name, "kind": "cli", "on_path": bool(path), "path": path or "",
                 "headless": None, "models": [], "default_model": "", "notes": ""}
        if name == "opencode" and path:
            entry["headless"] = True
            r = subprocess.run(["opencode", "models"], capture_output=True, text=True, timeout=30)
            if r.returncode == 0:
                entry["models"] = [l.strip() for l in r.stdout.splitlines() if l.strip()][:40]
        elif name == "hermes" and path:
            entry["headless"] = True
            r = subprocess.run(["hermes", "status"], capture_output=True, text=True, timeout=30)
            mm = re.search(r"Model:\s*(\S+)", r.stdout)
            pp = re.search(r"Provider:\s*(.+)", r.stdout)
            if mm:
                entry["default_model"] = mm.group(1)
                entry["models"] = [mm.group(1)]
                entry["notes"] = f"provider={pp.group(1).strip() if pp else '?'}"
        agents.append(entry)

    apps_dir = Path("/Applications")
    if apps_dir.exists():
        for app in apps_dir.iterdir():
            for kw in DESKTOP_KEYWORDS:
                if kw.lower() in app.name.lower() and app.name.endswith(".app"):
                    if not any(a["name"].lower() == kw.lower() and a["kind"] == "desktop" for a in agents):
                        notes, headless = "桌面应用，人工/MCP 通道", False
                        if kw == "DSH" and find_dsh_bin():
                            notes, headless = "无头CLI可用: dsh:<profile> 路由", True
                        if kw == "WorkBuddy" and find_codebuddy_bin():
                            notes, headless = "无头CLI可用: workbuddy:<model> 路由", True
                        agents.append({"name": kw, "kind": "desktop", "on_path": False,
                                       "path": str(app), "headless": headless, "models": [],
                                       "default_model": "", "notes": notes})
                    break
    return agents


def load_roster():
    rf = ROOT / "roster.json"
    return json.loads(rf.read_text(encoding="utf-8")) if rf.exists() else {}


def merge_roster(old: dict, agents: list) -> dict:
    prev = {a["name"]: a for a in old.get("agents", [])}
    for a in agents:
        p = prev.get(a["name"])
        if p:
            for k in ("models", "default_model", "notes"):
                if not a[k] and p.get(k):
                    a[k] = p[k]
            if a["kind"] == p.get("kind") and p.get("headless") is not None and a["headless"] is None:
                a["headless"] = p["headless"]
    out = {"bench_candidates": old.get("bench_candidates", list(FREE_MODELS) + CHEAP_PAID),
           "agents": agents}
    (ROOT / "roster.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    return out


def cmd_roster(args):
    old = load_roster()
    if old.get("agents") and not args.rescan:
        agents = old["agents"]
        print(f"使用现有花名册 roster.json（{len(agents)} 项，--rescan 重新扫描）")
    else:
        print("扫描本机 agent ...")
        agents = merge_roster(old, scan_roster())
        print(f"扫描完成，已写入 roster.json")
    agents_list = agents["agents"] if isinstance(agents, dict) else agents
    for a in agents_list:
        flag = "✅" if a.get("on_path") else ("🖥 " if a["kind"] == "desktop" else "❌")
        models = f"{len(a['models'])} 个模型" if a["models"] else (a["default_model"] or "-")
        print(f"{flag} {a['name']:<14} {a['kind']:<8} headless={str(a['headless']):<5} {models}")


def cmd_hr(args):
    positions = load_positions()
    roster = load_roster()
    if not roster.get("agents"):
        sys.exit("花名册为空，请先运行: python3 workbench.py roster")
    hr_backend = positions.get("hr", {}).get("backend", "hermes")
    bench_hint = "\n".join(f"- {p.name}" for p in sorted(STATE.glob("*bench*.md"))[-4:]) or "-（无实测记录，建议先跑 bench）"
    prompt = (
        f"{Path(positions['hr']['prompt']).read_text(encoding='utf-8')}\n\n---\n"
        f"# 花名册\n```json\n{json.dumps(roster, ensure_ascii=False, indent=1)[:4000]}\n```\n"
        f"# 当前岗位配置\n```json\n{json.dumps({k: v['backend'] for k, v in positions.items()}, ensure_ascii=False)}\n```\n"
        f"# 历史实测存档（可用 bench_candidates 同题对比，详见这些文件）\n{bench_hint}\n"
        f"# 任务\n{args.goal}\n\n请给出岗位人选建议（JSON）。"
    )
    print(f"HR({hr_backend}) 分析中 ...")
    out, err, rc, dt = worker(prompt, hr_backend, timeout=args.timeout)
    if rc != 0:
        sys.exit(f"HR 调用失败: {err[-300:]}")
    save_transcript("hr", f"# goal\n{args.goal}\n\n# output\n{out}",
                    {"role": "hr", "backend": hr_backend, "sec": f"{dt:.0f}", "rc": rc})
    print(out[:1500])
    jm = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", out, re.S)
    if not jm:
        sys.exit("HR 未输出可解析的 JSON 建议")
    try:
        advice = json.loads(jm.group(1))
    except json.JSONDecodeError as e:
        sys.exit(f"JSON 解析失败: {e}")
    valid = {a["name"] for a in roster["agents"] if a.get("on_path") or a.get("headless")}
    for pid, backend in advice.get("assignments", {}).items():
        head = backend.split(":")[0]
        is_valid = head.startswith("hermes") or "/" in head or head in valid
        mark = "✓" if is_valid else "⚠ 花名册中无此agent"
        print(f"  {pid:<10} → {backend}  {mark}  {advice.get('reasons', {}).get(pid, '')}")
    if args.apply:
        for pid, backend in advice.get("assignments", {}).items():
            if pid in positions:
                positions[pid]["backend"] = backend
        save_positions(positions)
        print("已写入 positions.json")


def cmd_status(args):
    out = ROOT / "state" / "dashboard.html"
    gen_dashboard(out)
    print(f"看板已生成: {out}")
    if args.open:
        subprocess.run(["open", str(out)])


def resolve_dsh_workspace(key: str):
    """把工作区标题或路径解析为绝对路径（查 ~/.dsh 注册表，否则原样当路径）。"""
    wf = Path.home() / ".dsh" / "storages" / "workspace.json"
    if wf.exists():
        try:
            data = json.loads(wf.read_text(encoding="utf-8"))
            for v in data.get("tables", {}).get("workspaces", {}).values():
                if v.get("title") == key or v.get("path") == key:
                    return v.get("path")
        except Exception:
            pass
    return key


def cmd_dsh_log(args):
    """直读 DSH 落盘会话，把「用户指令 ↔ DSH 回复」按需呈现（兜底通道；主通道是 comms/EXCHANGE.md）。

    DSH 会话存为 ~/.dsh/sessions/<项目>/session-*.jsonl.zstd（zstd 多帧拼接）。本机无 zstd 二进制，
    故用 node 内置 zlib.zstdDecompressSync 按帧解压，再抽取 user/assistant 轮次。
    """
    sessions_dir = Path.home() / ".dsh" / "sessions"
    if not sessions_dir.exists():
        sys.exit("未找到 ~/.dsh/sessions，无法直读 DSH 会话")
    ws_path = resolve_dsh_workspace(args.workspace) if args.workspace else None
    files = sorted(sessions_dir.rglob("*.jsonl.zstd"))
    if not files:
        sys.exit("~/.dsh/sessions 下没有会话文件")

    js = (
        "const fs=require('fs'),z=require('zlib');"
        "const MAGIC=Buffer.from([0x28,0xb5,0x2f,0xfd]);"
        "const fp=process.argv[process.argv.length-1];"
        "const buf=fs.readFileSync(fp);"
        "let segs=[],s=0,idx;"
        "while((idx=buf.indexOf(MAGIC,s))!==-1){if(segs.length)segs[segs.length-1].end=idx;segs.push({start:idx,end:buf.length});s=idx+4;}"
        "let o='';for(const x of segs){try{o+=z.zstdDecompressSync(buf.slice(x.start,x.end));}catch(e){}}"
        "process.stdout.write(o);"
    )
    shown = 0
    for f in files:
        try:
            r = subprocess.run(["node", "-e", js, str(f)], capture_output=True, text=True, timeout=30)
            text = r.stdout
        except Exception as e:
            print(f"[跳过] {f.name}: {e}")
            continue
        if not text or (ws_path and ws_path not in text):
            continue
        turns = []
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except Exception:
                continue
            t = obj.get("time")
            if obj.get("type") == "agent/inbox/spliced":
                for it in obj.get("data", {}).get("inserted", []):
                    if it.get("role") == "user":
                        txt = "".join(c.get("text", "") for c in it.get("content", []) if isinstance(c, dict))
                        turns.append((t, "user", txt))
            elif obj.get("type") == "assistant/message":
                msg = obj.get("data", {}).get("message", {})
                if msg.get("role") == "assistant":
                    txt = "".join(c.get("text", "") for c in msg.get("content", []) if isinstance(c, dict))
                    turns.append((t, "assistant", txt))
        if not turns:
            continue
        turns.sort(key=lambda x: (x[0] or 0))
        shown += 1
        print(f"\n===== 会话: {f.parent.name}/{f.name} =====")
        for t, role, txt in turns:
            ts = datetime.fromtimestamp(t / 1000).strftime("%m-%d %H:%M:%S") if t else "?"
            who = "👤用户" if role == "user" else "🤖DSH"
            body = txt.strip()
            if args.max and len(body) > args.max:
                body = body[:args.max] + " …[截断]"
            print(f"\n[{ts}] {who}:\n{body}")
    if shown == 0:
        print("未找到匹配的 DSH 会话（该工作区会话可能未落盘，或尚未发生）。"
              "日常同步请走各项目 comms/EXCHANGE.md（由 agent 自动写入）。")


def cmd_bus(args):
    """Phase 6: Event Bus —— 跨项目聚合 tail / 统计。"""
    if args.cmd == "tail":
        events = _bus.read_all(project=args.project, event_type=args.type,
                                task_id=args.task_id, since=args.since,
                                limit=args.limit if not args.watch else 0)
        if args.watch:
            # 先打历史（最近 limit 条）再 watch
            for ev in events[-args.limit:] if args.limit else events:
                print(_bus.fmt_event(ev))
            print("--- watch 模式（Ctrl-C 退出）---")
            offsets = {}
            try:
                while True:
                    for f in _bus.all_channel_files():
                        if args.project and f.stem != args.project:
                            continue
                        try:
                            lines = f.read_text(encoding="utf-8").splitlines()
                        except Exception:
                            continue
                        n = offsets.get(f, 0)
                        for line in lines[n:]:
                            if not line.strip():
                                continue
                            try:
                                ev = json.loads(line)
                            except Exception:
                                continue
                            if args.type and ev.get("event_type") != args.type:
                                continue
                            if args.task_id and ev.get("task_id") != args.task_id:
                                continue
                            if args.since and ev.get("timestamp", "") < args.since:
                                continue
                            ev["_channel"] = f.stem
                            print(_bus.fmt_event(ev))
                        offsets[f] = len(lines)
                    time.sleep(args.interval)
            except KeyboardInterrupt:
                print("\n退出 watch")
        else:
            if not events:
                print("（无事件）")
                return
            for ev in events:
                print(_bus.fmt_event(ev))
            print(f"\n共 {len(events)} 条")
    elif args.cmd == "stats":
        events = _bus.read_all(project=args.project, since=args.since)
        if not events:
            print("（无事件）")
            return
        by_type = _bus.summary_by_type(events)
        print("按 event_type 分布:")
        for t, n in sorted(by_type.items(), key=lambda x: -x[1]):
            print(f"  {t:<22} {n}")
        # 按项目
        by_proj: dict = {}
        for ev in events:
            p = ev.get("_channel", "?")
            by_proj[p] = by_proj.get(p, 0) + 1
        print("\n按项目分布:")
        for p, n in sorted(by_proj.items(), key=lambda x: -x[1]):
            print(f"  {p:<20} {n}")
        # 按角色
        by_role: dict = {}
        for ev in events:
            r = ev.get("role", "?")
            by_role[r] = by_role.get(r, 0) + 1
        print("\n按角色分布:")
        for r, n in sorted(by_role.items(), key=lambda x: -x[1]):
            print(f"  {r:<20} {n}")
        print(f"\n共 {len(events)} 条事件")
    else:
        sys.exit("用法: workbench.py bus {tail|stats}")


def cmd_orchestrate(args):
    """Phase 5: Orchestrator（HR Agent）单轮/循环调度。"""
    if args.card:
        c = _tc.load_task(args.card)
        if not c:
            sys.exit(f"任务卡不存在: {args.card}")
        if c.status in ("done", "running"):
            sys.exit(f"卡 {c.task_id} 状态 {c.status}，不重复派发")
        ok = _orch.orchestrate_one(c, timeout=args.timeout, no_route=args.no_route)
        sys.exit(0 if ok else 1)
    # 队列模式
    if args.loop:
        print("循环模式（Ctrl-C 退出）：每轮间隔", args.interval, "秒")
        try:
            while True:
                stats = _orch.orchestrate_round(timeout=args.timeout,
                                                no_route=args.no_route, limit=args.limit)
                print("\n" + "=" * 40)
                print(_orch.summary(stats))
                if stats["dispatched"] == 0:
                    print("队列空闲，休眠 ...")
                import time as _t
                _t.sleep(args.interval)
        except KeyboardInterrupt:
            print("\n退出循环")
            return
    stats = _orch.orchestrate_round(timeout=args.timeout,
                                    no_route=args.no_route, limit=args.limit)
    print("\n" + "=" * 40)
    print(_orch.summary(stats))
    if stats["approvals_pending"] > 0:
        print("\n⚠ 待人工批准事件（approval 由人工决定）:")
        for ev in _orch.pending_approvals():
            print(f"  [{ev.get('timestamp','')}] {ev.get('event_type')} task={ev.get('task_id')} {ev.get('message','')[:60]}")


def cmd_task(args):
    """Phase 4: Task Card 管理（list/show/create/scan）。"""
    if args.cmd == "list":
        cards = _tc.list_tasks(status=args.status)
        if not cards:
            print("（无任务卡）")
            return
        for c in cards:
            print(_tc.summary_line(c))
        print(f"\n共 {len(cards)} 张")
    elif args.cmd == "show":
        c = _tc.load_task(args.task_id)
        if not c:
            sys.exit(f"任务卡不存在: {args.task_id}")
        d = c.to_dict()
        print(json.dumps(d, ensure_ascii=False, indent=2))
    elif args.cmd == "create":
        roles = [r.strip() for r in (args.roles or "coder").split(",") if r.strip()]
        acc = [a.strip() for a in (args.accept or "").split(";") if a.strip()]
        c = _tc.create_task(args.title, args.workdir, roles, acceptance=acc,
                            priority=args.priority, trust_mode=args.trust or "")
        print(f"✓ 创建 {c.task_id}: {c.title}")
        print(_tc.summary_line(c))
    elif args.cmd == "scan":
        # 扫 tasks/*.json 里非 t- 前缀的旧 task 文件，生成摘要
        tdir = ROOT / "tasks"
        if not tdir.exists():
            print("tasks/ 不存在")
            return
        for f in sorted(tdir.glob("*.json")):
            if f.stem.startswith("t-"):
                continue
            try:
                spec = json.loads(f.read_text(encoding="utf-8"))
                print(f"  {f.name:<40} {spec.get('name', '?')[:50]}")
            except Exception:
                print(f"  {f.name:<40} (解析失败)")
    else:
        sys.exit("用法: workbench.py task {list|show|create|scan}")


def cmd_trust(args):
    """Phase 4: Trust Mode 查看/设置。"""
    if args.mode:
        _tc.set_trust_mode(args.mode)
        print(f"✓ 全局 Trust Mode → {args.mode}")
    else:
        print(f"当前全局 Trust Mode: {_tc.get_trust_mode()}")
        print("\n各模式权限矩阵:")
        for mode in _tc.ALL_TRUST_MODES:
            print(f"  {mode}:")
            for perm in ("read", "write", "delete", "shell", "network"):
                d = _tc.check_permission(perm, "/tmp/x", trust_mode=mode)
                mark = "✓ 放行" if d.allowed else "🔒 批准"
                print(f"    {perm:<8} {mark}")


def cmd_route(args):
    """Phase 3: 显示动态路由决策（explain / apply）。"""
    if args.role:
        rr = _router.route(args.role)
        print(_router.explain(rr))
        if args.apply:
            data = load_positions()           # {id: pos} 字典
            pos = data.get(args.role)
            if pos:
                old = pos["backend"]
                pos["backend"] = rr.model_id
                save_positions(data)          # 写回 {"positions": [...]} 格式
                print(f"\n✓ positions.json 已更新 {args.role}: {old} → {rr.model_id}")
    else:
        # 全角色
        results = _router.route_all()
        for role, rr in results.items():
            print(_router.explain(rr))
            print()
        if args.apply:
            data = load_positions()           # {id: pos} 字典
            changed = 0
            for rid, pos in data.items():
                rr = results.get(rid)
                if rr and rr.model_id and rr.model_id != pos["backend"]:
                    print(f"  {rid}: {pos['backend']} → {rr.model_id}")
                    pos["backend"] = rr.model_id
                    changed += 1
            save_positions(data)
            print(f"\n✓ positions.json 已更新（{changed} 个岗位）")


def cmd_health(args):
    """Model health check / list / sync / mark / init。"""
    if args.cmd == "list":
        health = _models.load_health()
        if not health:
            print("health 表为空，先跑: workbench.py health init 或 health sync")
            return
        items = list(health.values())
        if args.sort == "priority":
            items.sort(key=lambda m: (m.priority, m.model_id))
        elif args.sort == "latency":
            items.sort(key=lambda m: m.latency_p50_ms)
        else:
            items.sort(key=lambda m: m.model_id)
        print(f"\n{'model_id':<42} {'status':<14} {'tier':<7} {'p50ms':<7} {'err%':<5} {'caps'}")
        print("-" * 100)
        for m in items:
            err_pct = f"{m.error_rate_24h*100:.0f}%" if m.error_rate_24h else "0%"
            print(f"{m.model_id:<42} {m.status:<14} {m.cost_tier:<7} {m.latency_p50_ms:<7} {err_pct:<5} {','.join(m.capabilities)}")
        print(f"\n共 {len(items)} 个模型；status 分布: ", end="")
        from collections import Counter
        c = Counter(m.status for m in items)
        print(", ".join(f"{k}={v}" for k, v in c.most_common()))
    elif args.cmd == "check":
        if args.model:
            m = _models.check_model(args.model, timeout=args.timeout)
            print(f"{m.model_id}  status={m.status}  latency={m.latency_p50_ms}ms  err_rate={m.error_rate_24h}")
        else:
            print("探测所有 HEALTHY 模型（跳过 RATE_LIMITED/UNAVAILABLE 节省 quota）...")
            health = _models.check_all(timeout=args.timeout)
            print(f"探测完毕，{len(health)} 个模型")
            for mid, m in health.items():
                if m.last_check:
                    print(f"  {mid:<42} {m.status}")
    elif args.cmd == "sync":
        print("从 provider 同步模型列表（仅 opencode + hermes）...")
        health = _models.load_health()
        before = len(health)
        health = _models.sync_from_roster(health)
        health = _models.init_from_roster(health)
        from datetime import datetime
        _models.save_health(health, last_full_scan=datetime.now().astimezone().isoformat(timespec="seconds"))
        after = len(health)
        print(f"同步完成：{before} -> {after}（新增 {after-before} 个）")
    elif args.cmd == "mark":
        if not args.model or not args.status:
            sys.exit("用法: workbench.py health mark --model <model_id> --status DEPRECATED")
        if args.status not in _HEALTH_ALL_STATUS:
            sys.exit(f"status 必须是 {_HEALTH_ALL_STATUS} 之一")
        health = _models.load_health()
        if args.model not in health:
            health[args.model] = _models.ModelHealth(
                model_id=args.model, provider=_models.infer_provider(args.model),
                cost_tier=_models.infer_cost_tier(args.model), context_length=128000,
                capabilities=_models.infer_capabilities(args.model), last_check="",
                status=args.status, latency_p50_ms=0, error_rate_24h=0.0,
                quota_remaining=None, priority=10, last_success="", recent_failures=[],
                cooldown_until="", notes="created by mark")
        else:
            health[args.model].status = args.status
        _models.save_health(health)
        print(f"{args.model}  ->  {args.status}")
    elif args.cmd == "init":
        health = _models.load_health()
        health = _models.init_from_roster(health)
        from datetime import datetime
        _models.save_health(health, last_full_scan=datetime.now().astimezone().isoformat(timespec="seconds"))
        print(f"初始化完成：{len(health)} 个模型")
    else:
        sys.exit("用法: workbench.py health {list|check|sync|mark|init}")


def cmd_event(args):
    """读 channels/<project>.jsonl，tail 或 watch 模式。"""
    # workdir 来源：--workdir 显式 / ROOT 默认
    if args.workdir:
        wd = Path(args.workdir).resolve()
    else:
        wd = ROOT
    if not wd.exists():
        sys.exit(f"workdir 不存在: {wd}")
    pid = args.project
    chan = _channel_path(wd, pid)
    if not chan.exists() and _should_mirror(wd):
        alt = ROOT / "channels" / f"{pid}.jsonl"
        if alt.exists():
            print(f"[info] 项目方 channel 不存在，改读协作平台镜像: {alt}", file=sys.stderr)
            chan = alt
    # watch 模式：channel 暂不存在时 wait（最长 60s）而不退出
    if not chan.exists() and args.watch:
        print(f"[info] watch 模式：等 channel 创建 {chan} ...", file=sys.stderr)
        waited = 0
        while not chan.exists() and waited < 60:
            time.sleep(0.5)
            waited += 0.5
        if not chan.exists():
            sys.exit(f"watch 超时 60s，channel 仍未创建: {chan}")
        print(f"[info] channel 已创建", file=sys.stderr)
    if not chan.exists():
        sys.exit(f"channel 不存在: {chan}")
    # 过滤
    def matches(ev):
        if args.type and ev.event_type != args.type:
            return False
        if args.since:
            try:
                if ev.timestamp < args.since:
                    return False
            except Exception:
                pass
        return True
    # 拉历史
    events = _read_events(wd, pid, since=args.since)
    events = [e for e in events if matches(e)]
    if args.watch:
        # tail -f: 先打印历史，再轮询
        for e in events[-args.limit:]:
            print(e.to_jsonl())
        last_mtime = chan.stat().st_mtime
        last_size = chan.stat().st_size
        try:
            while True:
                time.sleep(0.5)
                m = chan.stat()
                if m.st_mtime != last_mtime or m.st_size != last_size:
                    last_mtime = m.st_mtime
                    last_size = m.st_size
                    new_events = [e for e in _read_events(wd, pid) if matches(e)]
                    # 只输出上次打印之后的事件
                    if events:
                        last_id = events[-1].event_id
                        new_events = [e for e in new_events if e.event_id != last_id]
                    for e in new_events:
                        print(e.to_jsonl())
                    events.extend(new_events)
        except KeyboardInterrupt:
            print("\n[exit watch]", file=sys.stderr)
    else:
        # tail 模式：默认取最近 limit 条
        shown = events[-args.limit:] if args.limit > 0 else events
        for e in shown:
            print(e.to_jsonl())
        print(f"\n--- 共 {len(events)} 条事件，本次显示 {len(shown)} 条 ---", file=sys.stderr)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("bench", help="候选模型同题实测")
    b.add_argument("--include-paid", action="store_true", help="附加 deepseek/glm 低价档一起测")
    b.add_argument("--timeout", type=int, default=180)
    b.set_defaults(fn=cmd_bench)

    p = sub.add_parser("plan", help="生成项目计划写入 context/PLAN.md")
    p.add_argument("goal")
    p.add_argument("--timeout", type=int, default=900)
    p.set_defaults(fn=cmd_plan)

    r = sub.add_parser("run", help="执行任务流水线")
    r.add_argument("taskfile")
    r.add_argument("--timeout", type=int, default=900)
    r.add_argument("--no-route", action="store_true", help="禁用动态路由，走 positions.json 静态默认")
    r.add_argument("--trust", choices=["safe", "developer", "autonomous"], help="本任务 Trust Mode（默认 config.json 全局值）")
    r.set_defaults(fn=cmd_run)

    st = sub.add_parser("status", help="生成可视化看板 state/dashboard.html")
    st.add_argument("--open", action="store_true", help="生成后用浏览器打开")
    st.set_defaults(fn=cmd_status)

    dl = sub.add_parser("dsh-log", help="直读 DSH 落盘会话：用户指令↔DSH回复（按需查看，兜底通道）")
    dl.add_argument("workspace", nargs="?", default=None, help="工作区标题或路径，省略则列出所有会话片段")
    dl.add_argument("--max", type=int, default=0, help="每条回复截断字数，0=不截断")
    dl.set_defaults(fn=cmd_dsh_log)

    ev = sub.add_parser("event", help="读 channels/<project>.jsonl（Phase 1 Event Schema）")
    ev.add_argument("project", help="项目 ID（workdir basename，如 '乐训'）")
    ev.add_argument("--workdir", help="workdir 绝对路径（默认 = workbench 根）")
    ev.add_argument("--type", help="按 event_type 过滤（如 task_completed）")
    ev.add_argument("--since", help="只显示该 ISO8601 时间之后的事件")
    ev.add_argument("--limit", type=int, default=50, help="tail 模式显示条数（watch 模式为初始历史）")
    ev.add_argument("--watch", action="store_true", help="watch 模式（tail -f）")
    ev.set_defaults(fn=cmd_event)

    bu = sub.add_parser("bus", help="Event Bus 跨项目聚合（Phase 6）")
    bu.add_argument("cmd", choices=["tail", "stats"])
    bu.add_argument("project", nargs="?", help="项目 ID 过滤（如 乐训）")
    bu.add_argument("--type", help="event_type 过滤")
    bu.add_argument("--task-id", dest="task_id", help="task_id 过滤")
    bu.add_argument("--since", help="ISO8601 之后")
    bu.add_argument("--limit", type=int, default=50)
    bu.add_argument("--watch", action="store_true", help="watch 模式（Ctrl-C 退出）")
    bu.add_argument("--interval", type=float, default=1.0, help="watch 轮询间隔秒")
    bu.set_defaults(fn=cmd_bus)

    orc = sub.add_parser("orchestrate", help="Orchestrator/HR Agent 调度（Phase 5）")
    orc.add_argument("--card", help="派发指定任务卡 ID")
    orc.add_argument("--limit", type=int, default=5, help="单轮最多派发数")
    orc.add_argument("--timeout", type=int, default=900, help="单 stage 超时（秒）")
    orc.add_argument("--no-route", action="store_true", help="禁用动态路由")
    orc.add_argument("--loop", action="store_true", help="循环模式（Ctrl-C 退出）")
    orc.add_argument("--interval", type=int, default=30, help="循环间隔秒")
    orc.set_defaults(fn=cmd_orchestrate)

    tk = sub.add_parser("task", help="Task Card 管理（Phase 4）")
    tk.add_argument("cmd", choices=["list", "show", "create", "scan"])
    tk.add_argument("task_id", nargs="?", help="show 用的任务 ID")
    tk.add_argument("--title", help="create: 标题")
    tk.add_argument("--workdir", default=str(ROOT), help="create: 工作目录")
    tk.add_argument("--roles", default="coder", help="create: 角色逗号列表")
    tk.add_argument("--accept", default="", help="create: 验收标准（分号分隔）")
    tk.add_argument("--priority", type=int, default=5)
    tk.add_argument("--trust", choices=["safe", "developer", "autonomous"])
    tk.add_argument("--status", help="list: 按状态过滤")
    tk.set_defaults(fn=cmd_task)

    tr = sub.add_parser("trust", help="Trust Mode 查看/设置（Phase 4）")
    tr.add_argument("mode", nargs="?", choices=["safe", "developer", "autonomous"])
    tr.set_defaults(fn=cmd_trust)

    ro = sub.add_parser("route", help="动态路由决策（Phase 3）")
    ro.add_argument("role", nargs="?", help="角色 id（planner/coder/reviewer/hr），缺省=全部")
    ro.add_argument("--apply", action="store_true", help="把路由结果写回 positions.json")
    ro.set_defaults(fn=cmd_route)

    he = sub.add_parser("health", help="Model Registry + Health（Phase 2）")
    he.add_argument("cmd", choices=["list", "check", "sync", "mark", "init"],
                    help="list=列所有; check=主动探测; sync=同步 provider 列表; mark=人工标记; init=从 roster 初始化")
    he.add_argument("--model", help="指定 model_id（用于 check/mark）")
    he.add_argument("--status", help="status 值（用于 mark）")
    he.add_argument("--sort", default="priority", choices=["priority", "latency", "name"], help="list 排序")
    he.add_argument("--timeout", type=int, default=30, help="check 单 model 超时（秒）")
    he.set_defaults(fn=cmd_health)

    ros = sub.add_parser("roster", help="扫描本机 agent 与模型，生成 roster.json 花名册")
    ros.add_argument("--rescan", action="store_true", help="忽略现有花名册重新扫描")
    ros.set_defaults(fn=cmd_roster)

    h = sub.add_parser("hr", help="人事顾问推荐岗位人选（--apply 保存）")
    h.add_argument("goal", help="任务描述，用于评估岗位需求")
    h.add_argument("--apply", action="store_true", help="将建议写入 positions.json")
    h.add_argument("--timeout", type=int, default=600)
    h.set_defaults(fn=cmd_hr)

    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
