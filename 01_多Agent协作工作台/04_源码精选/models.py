"""Model Registry + Health Monitor（Phase 2）。

数据来源：
- roster.json（install-time 静态模型列表）
- workbench/state/model_health.json（runtime 健康度）

三层检测（按权重）：
1. 被动检测（最高权重）—— run_stage 失败时自动写 health
2. 用户主动检测（workbench.py health check）
3. Provider 同步（workbench.py health sync）—— 仅更新模型列表与 default

状态机：
  HEALTHY ──(error_rate > 0.3 24h)──> RATE_LIMITED
  RATE_LIMITED ──(连续 3 次探测失败)──> UNAVAILABLE
  UNAVAILABLE ──(探测成功)──> HEALTHY（cooldown 1h）
  DEPRECATED ──(人工标记)──> 永久

原则：
- 不主动定时扫描
- 默认 12-24h 才允许用户主动探测一次
- 不消耗免费 provider 的高频 quota
"""

from __future__ import annotations

import json
import re
import subprocess
import time
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


# ── 状态常量 ────────────────────────────────────────────────────────

STATUS_HEALTHY = "HEALTHY"
STATUS_RATE_LIMITED = "RATE_LIMITED"
STATUS_UNAVAILABLE = "UNAVAILABLE"
STATUS_DEPRECATED = "DEPRECATED"
ALL_STATUS = (STATUS_HEALTHY, STATUS_RATE_LIMITED, STATUS_UNAVAILABLE, STATUS_DEPRECATED)


# ── 失败模式检测（被动） ────────────────────────────────────────────

FAILURE_PATTERNS = [
    # 永久性：命令/后端不存在（本地 CLI 未装或路径错）
    (r"FileNotFoundError|No such file or directory|command not found", STATUS_UNAVAILABLE, "backend_missing"),
    # 限流类
    (r"\b429\b", STATUS_RATE_LIMITED, "rate_limited"),
    (r"quota\s*(exceeded|limit)|insufficient.quota|\b402\b", STATUS_RATE_LIMITED, "quota"),
    (r"timeout|TIMEOUT\s+after", STATUS_RATE_LIMITED, "timeout"),
    (r"provider\s*(error|returned)|\b5\d\d\b", STATUS_RATE_LIMITED, "provider_error"),
    (r"\b401\b|\b403\b|unauthorized|forbidden", STATUS_RATE_LIMITED, "auth"),
]

PROBE_PROMPT = "1+1="  # ≤10 token


# ── 路径 ────────────────────────────────────────────────────────────

def _resolve_workbench_root() -> Path:
    return Path(__file__).resolve().parent


def health_path() -> Path:
    return _resolve_workbench_root() / "state" / "model_health.json"


def roster_path() -> Path:
    return _resolve_workbench_root() / "roster.json"


# ── cost_tier 启发式 ────────────────────────────────────────────────

_COST_RULES = [
    # (pattern, cost_tier)
    (re.compile(r"free|hy3-free|mimo-|nemotron-3-ultra-free|nemotron-3\.5-lightning-free", re.I), "free"),
    (re.compile(r"^hermes$|hermes:", re.I), "free"),
    (re.compile(r"glm-4\.5-flash|glm-4\.5-air|deepseek-v4-flash", re.I), "cheap"),
    (re.compile(r"^dsh$|dsh:", re.I), "cheap"),
    (re.compile(r"^workbuddy$|workbuddy:", re.I), "cheap"),
    (re.compile(r"glm-4\.5$|glm-4\.6$|deepseek-v4-pro", re.I), "mid"),
    (re.compile(r"glm-4\.7|glm-5", re.I), "premium"),
    (re.compile(r"workbuddy:glm-5", re.I), "premium"),
]


def infer_cost_tier(model_id: str) -> str:
    for pat, tier in _COST_RULES:
        if pat.search(model_id):
            return tier
    return "cheap"  # 默认 cheap 而非 free：未识别模型不可信赖


# ── capabilities 启发式 ─────────────────────────────────────────────

_CAP_RULES = [
    (re.compile(r"nemotron-3-ultra|reasoning|pro|plan", re.I), "reasoning"),
    (re.compile(r"coder|hy3|x-preview|code|qwen|deepseek", re.I), "code"),
    (re.compile(r"v4-pro|200k|128k|long|glm-4\.7", re.I), "long_ctx"),
    (re.compile(r"vision|vl", re.I), "vision"),
    (re.compile(r"flashx|fast|turbo|lightning", re.I), "fast"),
]


def infer_capabilities(model_id: str) -> List[str]:
    caps = set()
    for pat, cap in _CAP_RULES:
        if pat.search(model_id):
            caps.add(cap)
    # 默认至少有 code
    if not caps:
        caps.add("code")
    return sorted(caps)


# ── provider 推断 ───────────────────────────────────────────────────

def infer_provider(model_id: str) -> str:
    if model_id.startswith("opencode/"):
        return "opencode-free"
    if model_id.startswith("zhipuai/") or "glm" in model_id.lower():
        return "zhipuai"
    if model_id.startswith("deepseek/") or "deepseek" in model_id.lower():
        return "deepseek"
    if model_id.startswith("hermes") or model_id == "hermes":
        return "nous-portal"
    if model_id.startswith("dsh") or model_id == "dsh":
        return "deepseek-dsh"
    if model_id.startswith("workbuddy") or model_id == "workbuddy":
        return "codebuddy"
    return "unknown"


# ── 数据结构 ────────────────────────────────────────────────────────

@dataclass
class FailureRecord:
    ts: str           # ISO8601
    error: str        # 错误模式名


@dataclass
class ModelHealth:
    model_id: str
    provider: str
    cost_tier: str
    context_length: int
    capabilities: List[str]
    last_check: str           # ISO8601，最后一次主动探测时间
    status: str              # HEALTHY / RATE_LIMITED / UNAVAILABLE / DEPRECATED
    latency_p50_ms: int      # 中位延迟（ms）
    error_rate_24h: float    # 0.0-1.0
    quota_remaining: Optional[int]
    priority: int            # 数字小=优先
    last_success: str        # ISO8601
    recent_failures: List[FailureRecord] = field(default_factory=list)
    cooldown_until: str = "" # UNAVAILABLE 升 HEALTHY 后 1h 内的冷却期
    notes: str = ""

    def to_dict(self) -> dict:
        d = asdict(self)
        return d

    @staticmethod
    def from_dict(d: dict) -> "ModelHealth":
        d = dict(d)
        d["recent_failures"] = [FailureRecord(**f) for f in d.get("recent_failures", [])]
        return ModelHealth(**d)


# ── 持久化 ──────────────────────────────────────────────────────────

def load_health() -> Dict[str, ModelHealth]:
    """读 state/model_health.json。返回 {model_id: ModelHealth}。"""
    p = health_path()
    if not p.exists():
        return {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        out = {}
        for mid, m in data.get("models", {}).items():
            try:
                out[mid] = ModelHealth.from_dict(m)
            except Exception:
                continue
        return out
    except Exception:
        return {}


def save_health(health: Dict[str, ModelHealth], *, last_full_scan: Optional[str] = None) -> None:
    """写 state/model_health.json。"""
    p = health_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    out = {
        "version": 1,
        "models": {mid: m.to_dict() for mid, m in health.items()},
    }
    if last_full_scan is not None:
        out["last_full_scan"] = last_full_scan
    p.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")


# ── 初始化：roster → health ────────────────────────────────────────

def init_from_roster(health: Dict[str, ModelHealth]) -> Dict[str, ModelHealth]:
    """从 roster.json 拉所有 model_id，未在 health 里的初始化为 HEALTHY。"""
    rp = roster_path()
    if not rp.exists():
        return health
    try:
        roster = json.loads(rp.read_text(encoding="utf-8"))
    except Exception:
        return health
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    # agent 名 → backend 前缀（worker() 路由用）
    AGENT_PREFIX = {
        "opencode": "opencode/",
        "hermes": "hermes:",
        "dsh": "dsh:",
        "workbuddy": "workbuddy:",
    }
    for agent in roster.get("agents", []):
        aname = (agent.get("name") or "").strip().lower()
        prefix = AGENT_PREFIX.get(aname, "")
        for mid_raw in agent.get("models", []):
            mid = mid_raw
            # 归一化：给非 opencode 后端补前缀；hermes 的描述性名字截到冒号前
            if prefix and not mid.startswith(prefix) and prefix != "opencode/":
                # hermes 模型名常带描述（"hy3-free (OpenCode Free)"），截取第一段
                clean = mid.split(" (")[0].strip()
                mid = prefix + clean
            if mid in health:
                continue
            # 未在 health 里的：初始化为 HEALTHY（last_check 留空表示未探测过）
            health[mid] = ModelHealth(
                model_id=mid,
                provider=infer_provider(mid),
                cost_tier=infer_cost_tier(mid),
                context_length=128000,
                capabilities=infer_capabilities(mid),
                last_check="",
                status=STATUS_HEALTHY,  # 未知模型先标 HEALTHY，run 失败会被动降级
                latency_p50_ms=0,
                error_rate_24h=0.0,
                quota_remaining=None,
                priority=10,  # 默认低优先级，第一次被用后调整
                last_success="",
                recent_failures=[],
                cooldown_until="",
                notes=f"from roster[{agent.get('name','?')}]",
            )
    return health


# ── 24h 窗口修剪 ────────────────────────────────────────────────────

def _prune_failures(m: ModelHealth, now: datetime) -> None:
    """保留 24h 内的 failure，重算 error_rate_24h。"""
    cutoff = now - timedelta(hours=24)
    kept: List[FailureRecord] = []
    for f in m.recent_failures:
        try:
            ft = datetime.fromisoformat(f.ts)
        except Exception:
            continue
        if ft >= cutoff:
            kept.append(f)
    m.recent_failures = kept
    # 24h 成功率：估算每次失败 + 1 次成功 = 2 attempts
    n_fail = len(kept)
    # 假设每次 success/failure 是 1 次 attempt；保守估 error_rate = fail/(fail+success_estimate)
    # 简化：error_rate = n_fail / max(1, n_fail + 1)  # 至少 1 次成功
    m.error_rate_24h = round(n_fail / max(1, n_fail + 1), 3)


# ── 状态转移 ────────────────────────────────────────────────────────

def _transition(m: ModelHealth, new_status: str, now: datetime) -> None:
    if m.status == new_status:
        return
    m.status = new_status
    if new_status == STATUS_HEALTHY:
        # 1h 冷却
        m.cooldown_until = (now + timedelta(hours=1)).isoformat(timespec="seconds")
    elif new_status == STATUS_UNAVAILABLE:
        m.cooldown_until = ""


# ── 被动记录（run_stage 失败时调用） ────────────────────────────────

def record_failure(model_id: str, error: str, stderr: str = "") -> Optional[ModelHealth]:
    """run_stage 失败时被动记录。返回更新后的 ModelHealth。"""
    health = load_health()
    if model_id not in health:
        # 未知 model，先建一条
        health[model_id] = ModelHealth(
            model_id=model_id,
            provider=infer_provider(model_id),
            cost_tier=infer_cost_tier(model_id),
            context_length=128000,
            capabilities=infer_capabilities(model_id),
            last_check="",
            status=STATUS_HEALTHY,
            latency_p50_ms=0,
            error_rate_24h=0.0,
            quota_remaining=None,
            priority=10,
            last_success="",
            recent_failures=[],
            cooldown_until="",
            notes="auto-created from run failure",
        )
    m = health[model_id]
    now = datetime.now().astimezone()
    # 匹配错误模式
    pattern_status = STATUS_RATE_LIMITED
    matched_pattern = "unknown"
    for pat, status, name in FAILURE_PATTERNS:
        if re.search(pat, error + " " + stderr, re.I):
            pattern_status = status
            matched_pattern = name
            break
    # 记录 failure
    m.recent_failures.append(FailureRecord(ts=now.isoformat(timespec="seconds"), error=matched_pattern))
    _prune_failures(m, now)
    # 状态转移
    if pattern_status == STATUS_RATE_LIMITED:
        if m.error_rate_24h > 0.3:
            _transition(m, STATUS_RATE_LIMITED, now)
    else:
        _transition(m, pattern_status, now)
    # 连续 3 次失败升级 UNAVAILABLE
    if len(m.recent_failures) >= 3 and m.status == STATUS_RATE_LIMITED:
        _transition(m, STATUS_UNAVAILABLE, now)
    save_health(health)
    return m


def record_success(model_id: str, latency_ms: int) -> Optional[ModelHealth]:
    """run_stage 成功时被动记录。"""
    health = load_health()
    if model_id not in health:
        return None
    m = health[model_id]
    now = datetime.now().astimezone()
    m.last_success = now.isoformat(timespec="seconds")
    # 滚动 p50：取最近 5 次成功平均（简化：算术平均 + 大致 p50）
    m.latency_p50_ms = int((m.latency_p50_ms * 4 + latency_ms) / 5) if m.latency_p50_ms else int(latency_ms)
    # 探测成功：若在 cooldown 期间或状态是 UNAVAILABLE，升 HEALTHY
    if m.status in (STATUS_UNAVAILABLE, STATUS_RATE_LIMITED):
        _transition(m, STATUS_HEALTHY, now)
    # 提升 priority：成功一次 priority -= 1，最低 1
    if m.priority > 1:
        m.priority = max(1, m.priority - 1)
    save_health(health)
    return m


# ── 主动探测 ────────────────────────────────────────────────────────

def detect_failure_pattern(text: str) -> Tuple[str, str]:
    """匹配错误模式，返回 (status, name)。默认 (RATE_LIMITED, unknown)。"""
    for pat, status, name in FAILURE_PATTERNS:
        if re.search(pat, text, re.I):
            return status, name
    return STATUS_RATE_LIMITED, "unknown"


def probe_model(model_id: str, timeout: int = 30) -> Tuple[bool, int, str]:
    """发 PROBE_PROMPT 探测模型。返回 (ok, latency_ms, output_or_error)。"""
    t0 = time.time()
    try:
        # 借用 workbench.worker（延迟 import 避免循环）
        from workbench import worker
        out, err, rc, dt = worker(PROBE_PROMPT, model_id, cwd=None, timeout=timeout)
        latency_ms = int(dt * 1000)
        if rc == 0 and out and len(out.strip()) >= 1:
            return True, latency_ms, out.strip()[:200]
        # 失败
        msg = (err or out or "").strip()[:300]
        return False, latency_ms, msg or f"rc={rc}"
    except Exception as e:
        return False, int((time.time() - t0) * 1000), f"{type(e).__name__}: {e}"


# ── Provider 同步（仅更新模型列表） ─────────────────────────────────

def sync_from_roster(health: Dict[str, ModelHealth]) -> Dict[str, ModelHealth]:
    """调 provider 模型列表（目前只 opencode/hermes），新增/更新模型条目。"""
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    # opencode
    try:
        r = subprocess.run(["opencode", "models"], capture_output=True, text=True, timeout=30)
        if r.returncode == 0:
            for line in r.stdout.splitlines():
                mid = line.strip()
                if mid and mid not in health:
                    health[mid] = ModelHealth(
                        model_id=mid,
                        provider=infer_provider(mid),
                        cost_tier=infer_cost_tier(mid),
                        context_length=128000,
                        capabilities=infer_capabilities(mid),
                        last_check="",
                        status=STATUS_HEALTHY,
                        latency_p50_ms=0,
                        error_rate_24h=0.0,
                        quota_remaining=None,
                        priority=10,
                        last_success="",
                        recent_failures=[],
                        cooldown_until="",
                        notes="synced from opencode models",
                    )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass
    # hermes
    try:
        r = subprocess.run(["hermes", "status"], capture_output=True, text=True, timeout=30)
        if r.returncode == 0:
            mm = re.search(r"Model:\s*(\S+)", r.stdout)
            if mm:
                mid = mm.group(1)
                if mid not in health:
                    health[mid] = ModelHealth(
                        model_id=mid,
                        provider=infer_provider(mid),
                        cost_tier=infer_cost_tier(mid),
                        context_length=128000,
                        capabilities=infer_capabilities(mid),
                        last_check="",
                        status=STATUS_HEALTHY,
                        latency_p50_ms=0,
                        error_rate_24h=0.0,
                        quota_remaining=None,
                        priority=10,
                        last_success="",
                        recent_failures=[],
                        cooldown_until="",
                        notes="synced from hermes status",
                    )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass
    return health


# ── 高层 API：health 检查流程 ───────────────────────────────────────

def check_model(model_id: str, timeout: int = 30) -> ModelHealth:
    """主动探测单个 model，更新 health 表。"""
    health = load_health()
    if model_id not in health:
        health[model_id] = ModelHealth(
            model_id=model_id,
            provider=infer_provider(model_id),
            cost_tier=infer_cost_tier(model_id),
            context_length=128000,
            capabilities=infer_capabilities(model_id),
            last_check="",
            status=STATUS_HEALTHY,
            latency_p50_ms=0,
            error_rate_24h=0.0,
            quota_remaining=None,
            priority=10,
            last_success="",
            recent_failures=[],
            cooldown_until="",
            notes="created by health check",
        )
    m = health[model_id]
    now = datetime.now().astimezone()
    ok, latency_ms, msg = probe_model(model_id, timeout=timeout)
    m.last_check = now.isoformat(timespec="seconds")
    if ok:
        record_success(model_id, latency_ms)
        # 重新 load 拿到最新
        return load_health()[model_id]
    else:
        status, name = detect_failure_pattern(msg)
        # 直接写 failure
        m.recent_failures.append(FailureRecord(ts=now.isoformat(timespec="seconds"), error=name))
        _prune_failures(m, now)
        if m.error_rate_24h > 0.3:
            _transition(m, STATUS_RATE_LIMITED, now)
        if len(m.recent_failures) >= 3 and m.status == STATUS_RATE_LIMITED:
            _transition(m, STATUS_UNAVAILABLE, now)
        save_health(health)
        return m


def check_all(timeout: int = 30) -> Dict[str, ModelHealth]:
    """探测所有 HEALTHY 模型（不探测 RATE_LIMITED/UNAVAILABLE 节省 quota）。"""
    health = load_health()
    out = {}
    for mid, m in health.items():
        if m.status == STATUS_DEPRECATED:
            continue
        if m.status != STATUS_HEALTHY:
            # 跳过限流/不可用模型节省探测
            out[mid] = m
            continue
        out[mid] = check_model(mid, timeout=timeout)
    return out


# ── 工具函数 ────────────────────────────────────────────────────────

def get_health_dict() -> Dict[str, dict]:
    """返回 {model_id: dict}（JSON 友好）。"""
    health = load_health()
    return {mid: m.to_dict() for mid, m in health.items()}


def filter_healthy(health: Dict[str, ModelHealth]) -> Dict[str, ModelHealth]:
    return {mid: m for mid, m in health.items() if m.status == STATUS_HEALTHY}
