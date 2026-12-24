#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
楚宴 · 任务队列守护脚本（WorkBuddy 执行端）
按《工作区/自动化对接协议.md》第五节实现：
- 每 20 秒轮询 工作区/队列/待执行/ 下的 *.task.txt
- 解析头部（# TASK 编号 / # 目标 / # 超时 / # 安全边界）与 --- 之后的 shell 命令
- 执行前安全校验：拒绝 rm -rf、任何未加 -i 的 rm 删除操作、写入路径触碰 改后正文
- 执行结果写入 工作区/回执/<编号>.result.md
- 成功移入 已完成/，失败/超时/被拒移入 失败/
仅使用 Python 标准库。
"""

import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

BASE = Path("~/Desktop/楚宴")
DIR_PENDING = BASE / "工作区" / "队列" / "待执行"
DIR_RUNNING = BASE / "工作区" / "队列" / "运行中"
DIR_DONE = BASE / "工作区" / "队列" / "已完成"
DIR_FAILED = BASE / "工作区" / "队列" / "失败"
DIR_RECEIPT = BASE / "工作区" / "回执"

POLL_INTERVAL = 20          # 秒
DEFAULT_TIMEOUT = 300       # 秒
MAX_OUTPUT_CHARS = 20000    # 回执中输出截尾长度


def log(msg: str) -> None:
    ts = datetime.now().isoformat(timespec="seconds")
    print(f"[{ts}] {msg}", flush=True)


def parse_task(path: Path):
    """解析任务文件，返回 (编号, 头部dict, 命令文本)。"""
    text = path.read_text(encoding="utf-8")
    header_lines, body_lines = [], []
    in_body = False
    for line in text.splitlines():
        if not in_body and line.strip() == "---":
            in_body = True
            continue
        (body_lines if in_body else header_lines).append(line)

    header = {}
    task_id = path.stem.replace(".task", "")
    for line in header_lines:
        m = re.match(r"^#\s*TASK\s+(\S+)", line)
        if m:
            task_id = m.group(1)
            continue
        m = re.match(r"^#\s*([^：:]+)[：:]\s*(.*)$", line)
        if m:
            header[m.group(1).strip()] = m.group(2).strip()

    try:
        timeout = int(header.get("超时", DEFAULT_TIMEOUT))
    except ValueError:
        timeout = DEFAULT_TIMEOUT

    command = "\n".join(body_lines).strip()
    return task_id, header, command, timeout


def safety_check(command: str):
    """安全校验。返回 None 表示通过，否则返回拒绝原因字符串。"""
    for raw_line in command.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        # 1) 拒绝 rm -rf（含 -fr、-Rf 等变体写法里的 rf/fr 组合）
        if re.search(r"\brm\s+[^|;]*\b-?[a-zA-Z]*[rR][a-zA-Z]*[fF][a-zA-Z]*\b", line) \
           or re.search(r"\brm\s+[^|;]*\b-?[a-zA-Z]*[fF][a-zA-Z]*[rR][a-zA-Z]*\b", line):
            return f"命令包含 rm 递归强制删除（rm -rf 类）：{line}"
        # 2) 拒绝任何未加 -i 的 rm 删除操作
        for m in re.finditer(r"(?:^|[;&|]\s*|\()(\s*rm)\s+([^;|&)]*)", line):
            args = m.group(2)
            if "-i" not in args.split():
                return f"命令包含未加 -i 的 rm 删除操作：{line}"
        # 3) 拒绝写入路径触碰 改后正文
        if "改后正文" in line:
            # 仅允许明确只读类命令（ls/cat/find/grep/head/tail 等不带重定向）
            has_redirect = re.search(r"(?<![0-9<>])>>?|(?<![0-9])>", line)
            write_verbs = re.search(
                r"\b(mv|cp|touch|mkdir|tee|sed\s+-i|perl\s+-[pi]|python3?\s+-c|dd|install|rsync)\b", line)
            if has_redirect or write_verbs:
                return f"命令疑似写入 改后正文（只读区）：{line}"
    return None


def count_lines(path: Path) -> int:
    try:
        with path.open("r", encoding="utf-8", errors="replace") as f:
            return sum(1 for _ in f)
    except OSError:
        return -1


def collect_outputs(before: set) -> str:
    """列出工作区/草稿/工具/协作 下执行后新增或变更的文件（粗略扫描）。"""
    items = []
    for sub in ("工作区", "草稿", "工具", "协作", "设定集"):
        root = BASE / sub
        if not root.is_dir():
            continue
        for p in root.rglob("*"):
            if not p.is_file():
                continue
            try:
                mtime = p.stat().st_mtime
            except OSError:
                continue
            key = str(p)
            if key not in before or before[key] != mtime:
                n = count_lines(p)
                items.append(f"- {p}（{n} 行）")
    return "\n".join(items) if items else "无"


def snapshot() -> dict:
    snap = {}
    for sub in ("工作区", "草稿", "工具", "协作", "设定集"):
        root = BASE / sub
        if not root.is_dir():
            continue
        for p in root.rglob("*"):
            if p.is_file():
                try:
                    snap[str(p)] = p.stat().st_mtime
                except OSError:
                    pass
    return snap


def write_receipt(task_id, status, command, exit_code, output, outputs, note):
    ts = datetime.now().isoformat(timespec="seconds")
    if len(output) > MAX_OUTPUT_CHARS:
        output = output[:MAX_OUTPUT_CHARS] + f"\n……（输出超长，已截尾，原长 {len(output)} 字符）"
    receipt = (
        f"# RESULT {task_id}\n"
        f"状态：{status}\n"
        f"时间：{ts}\n"
        f"命令：\n{command}\n"
        f"退出码：{exit_code}\n"
        f"输出：\n{output if output else '（无）'}\n"
        f"产出文件：\n{outputs}\n"
        f"异常/不确定：{note}\n"
    )
    path = DIR_RECEIPT / f"{task_id}.result.md"
    path.write_text(receipt, encoding="utf-8")
    return path


def move_task(src: Path, dest_dir: Path) -> Path:
    dest = dest_dir / src.name
    shutil.move(str(src), str(dest))
    return dest


def run_task(path: Path) -> None:
    task_id, header, command, timeout = parse_task(path)
    log(f"发现任务 {task_id}（超时 {timeout}s），移入运行中")
    running_path = move_task(path, DIR_RUNNING)

    if not command:
        write_receipt(task_id, "失败", "（空命令）", "-1", "", "无", "任务文件缺少 --- 之后的命令体")
        move_task(running_path, DIR_FAILED)
        log(f"任务 {task_id} 被拒绝：空命令")
        return

    # 安全校验
    reason = safety_check(command)
    if reason:
        write_receipt(task_id, "失败", command, "-1", "", "无", f"安全校验拒绝执行：{reason}")
        move_task(running_path, DIR_FAILED)
        log(f"任务 {task_id} 被安全校验拒绝：{reason}")
        return

    before = snapshot()
    output, exit_code, note = "", 0, "无"
    try:
        proc = subprocess.run(
            command, shell=True, executable="/bin/zsh",
            cwd=str(BASE), capture_output=True, text=True,
            timeout=timeout,
        )
        exit_code = proc.returncode
        output = (proc.stdout or "") + (("\n--- stderr ---\n" + proc.stderr) if proc.stderr else "")
    except subprocess.TimeoutExpired as e:
        exit_code = "-2"
        output = (e.stdout or "") if isinstance(e.stdout, str) else ""
        if e.stderr and isinstance(e.stderr, str):
            output += "\n--- stderr ---\n" + e.stderr
        note = f"执行超时（>{timeout}s），进程已被终止"
    except Exception as e:  # noqa: BLE001
        exit_code = "-3"
        note = f"执行器异常：{e!r}"

    outputs = collect_outputs(before)
    status = "成功" if exit_code == 0 else "失败"
    write_receipt(task_id, status, command, exit_code, output, outputs, note)
    move_task(running_path, DIR_DONE if status == "成功" else DIR_FAILED)
    log(f"任务 {task_id} {status}（退出码 {exit_code}）")


def main() -> None:
    for d in (DIR_PENDING, DIR_RUNNING, DIR_DONE, DIR_FAILED, DIR_RECEIPT):
        d.mkdir(parents=True, exist_ok=True)
    log(f"守护脚本启动，每 {POLL_INTERVAL}s 轮询 {DIR_PENDING}")
    try:
        while True:
            try:
                tasks = sorted(DIR_PENDING.glob("*.task.txt"))
                for t in tasks:
                    run_task(t)
            except Exception as e:  # noqa: BLE001
                log(f"轮询异常（已吞掉，继续运行）：{e!r}")
            time.sleep(POLL_INTERVAL)
    except KeyboardInterrupt:
        log("收到 KeyboardInterrupt，守护脚本退出")
        sys.exit(0)


if __name__ == "__main__":
    main()
