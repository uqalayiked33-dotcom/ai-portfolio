"""Dynamic Router（Phase 3）—— 确定性评分路由，非 LLM。

评分公式（用户要求：capability + health + history − cost − latency）：
  score = w_cap*capability + w_health*health + w_hist*history
          − w_cost*cost_penalty − w_lat*latency_penalty

其中：
  capability  ∈ [0,1]  角色能力匹配度（模型 capabilities ∩ 角色需求）
  health      ∈ [0,1]  1 − error_rate_24h，DEPRECATED/UNAVAILABLE 直接出局
  history     ∈ [0,1]  priority 字段映射（priority=1 → 1.0，priority=10 → 0.1）
  cost_penalty ∈ [0,1] cost_tier 映射（free=0, cheap=0.2, mid=0.5, premium=1.0）
  latency_penalty ∈ [0,1]  latency_p50_ms 归一化（>30s 满 penalty）

默认权重（可被 router.json 覆盖）：
  w_cap=0.35, w_health=0.25, w_hist=0.15, w_cost=0.15, w_lat=0.10

路由策略：
  1. 候选 = health 表中 HEALTHY 且 backend 类型可用
  2. 过滤 DEPRECATED/UNAVAILABLE/RATE_LIMITED（cooldown 内）
  3. 打分排序，取 top-N
  4. fallback：全失败时退 positions.json 静态默认

设计原则（用户要求）：
- 确定性：同输入同输出，无随机性，可单测
- 非模型调用：评分纯本地计算，零 quota 消耗
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import models as _m

# ── 角色能力需求（与 positions.json 的 role id 对应） ──────────────
ROLE_CAPABILITY_REQUIREMENTS: Dict[str, List[str]] = {
    "planner":  ["reasoning", "long_ctx"],
    "coder":    ["code"],
    "reviewer": ["code", "reasoning"],
    "hr":       ["reasoning"],
    "default":  ["code"],
}

# cost_tier → penalty
COST_PENALTY = {"free": 0.0, "cheap": 0.2, "mid": 0.5, "premium": 1.0}

# 默认权重
DEFAULT_WEIGHTS = {
    "capability": 0.35,
    "health": 0.25,
    "history": 0.15,
    "cost": 0.15,
    "latency": 0.10,
}

# latency 归一化上限（ms）：超过此值满 penalty
LATENCY_CAP_MS = 30_000


def _root() -> Path:
    return Path(__file__).resolve().parent


def router_config_path() -> Path:
    return _root() / "router.json"


def load_config() -> dict:
    """读 router.json（可选配置覆盖权重/角色需求）。"""
    p = router_config_path()
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}


def load_positions() -> List[dict]:
    p = _root() / "positions.json"
    if not p.exists():
        return []
    try:
        return json.loads(p.read_text(encoding="utf-8")).get("positions", [])
    except Exception:
        return []


# ── 评分组件 ────────────────────────────────────────────────────────

def capability_score(model_id: str, caps: List[str], role: str) -> float:
    """角色能力匹配度 ∈ [0,1]。"""
    req = ROLE_CAPABILITY_REQUIREMENTS.get(role, ROLE_CAPABILITY_REQUIREMENTS["default"])
    if not req:
        return 0.5
    have = set(caps)
    matched = sum(1 for r in req if r in have)
    return matched / len(req)


def health_score(m: _m.ModelHealth) -> float:
    """健康度 ∈ [0,1] = 1 − error_rate_24h。"""
    return max(0.0, 1.0 - m.error_rate_24h)


def history_score(m: _m.ModelHealth) -> float:
    """历史优先级 ∈ [0,1]。
    - priority=1 → 1.0，priority=10 → 0.1（被成功调用过会降 priority）
    - 额外：latency_p50_ms>0 视为已实测可用，给 +0.3 加成（避免选未验证模型）
    """
    p = max(1, min(10, m.priority))
    base = (10 - p) / 9.0
    if m.latency_p50_ms and m.latency_p50_ms > 0:
        base = min(1.0, base + 0.3)
    return base


def cost_penalty(model_id: str, tier: str) -> float:
    return COST_PENALTY.get(tier, 0.2)


def latency_penalty(latency_ms: int) -> float:
    if latency_ms <= 0:
        return 0.0  # 未探测过，不惩罚
    return min(1.0, latency_ms / LATENCY_CAP_MS)


# ── 候选过滤 ────────────────────────────────────────────────────────

def available_candidates(health: Dict[str, _m.ModelHealth]) -> List[str]:
    """过滤出可用候选（HEALTHY 且不在 cooldown）。"""
    now = datetime.now().astimezone()
    out = []
    for mid, m in health.items():
        if m.status not in (_m.STATUS_HEALTHY,):
            continue
        # cooldown 检查（UNAVAILABLE 恢复后 1h 内冷却）
        if m.cooldown_until:
            try:
                if datetime.fromisoformat(m.cooldown_until) > now:
                    continue
            except Exception:
                pass
        out.append(mid)
    return out


# ── 主入口 ──────────────────────────────────────────────────────────

@dataclass
class RouteResult:
    role: str
    model_id: str
    score: float
    breakdown: Dict[str, float] = field(default_factory=dict)
    fallback: bool = False
    reason: str = ""


def route(role: str, task_hint: str = "") -> RouteResult:
    """为角色选模型。确定性：同输入同输出。"""
    cfg = load_config()
    weights = {**DEFAULT_WEIGHTS, **cfg.get("weights", {})}
    health = _m.load_health()

    pos_list = load_positions()
    pos = next((p for p in pos_list if p["id"] == role), None)
    static_default = pos["backend"] if pos else None

    cands = available_candidates(health)
    if not cands:
        # 全军覆没 → fallback 静态默认
        return RouteResult(role=role, model_id=static_default or "", score=0.0,
                           breakdown={}, fallback=True,
                           reason="no available candidates (all degraded)")

    best_mid, best_score, best_bd = None, -1e9, None
    for mid in cands:
        m = health[mid]
        cap = capability_score(mid, m.capabilities, role)
        hlt = health_score(m)
        hist = history_score(m)
        cst = cost_penalty(mid, m.cost_tier)
        lat = latency_penalty(m.latency_p50_ms)
        score = (weights["capability"] * cap
                 + weights["health"] * hlt
                 + weights["history"] * hist
                 - weights["cost"] * cst
                 - weights["latency"] * lat)
        if score > best_score:
            best_mid, best_score, best_bd = mid, score, {
                "capability": round(cap, 3),
                "health": round(hlt, 3),
                "history": round(hist, 3),
                "cost_penalty": round(cst, 3),
                "latency_penalty": round(lat, 3),
            }
    return RouteResult(role=role, model_id=best_mid, score=round(best_score, 4),
                       breakdown=best_bd, fallback=False, reason="")


def route_all() -> Dict[str, "RouteResult"]:
    """为 positions.json 所有角色路由。"""
    out: Dict[str, RouteResult] = {}
    for pos in load_positions():
        out[pos["id"]] = route(pos["id"])
    return out


# ── fallback：全失败时的静态默认（positions.json） ─────────────────

def static_fallback(role: str) -> Optional[str]:
    pos_list = load_positions()
    pos = next((p for p in pos_list if p["id"] == role), None)
    return pos["backend"] if pos else None


# ── route explain：人可读路由决策 ──────────────────────────────────

def explain(rr: RouteResult) -> str:
    lines = [f"role={rr.role}  →  {rr.model_id}  score={rr.score}"]
    if rr.fallback:
        lines.append(f"  [fallback] {rr.reason}")
    else:
        for k in ("capability", "health", "history", "cost_penalty", "latency_penalty"):
            v = rr.breakdown.get(k, 0)
            lines.append(f"  {k:<18} = {v}")
    return "\n".join(lines)


# ── 测试入口 ───────────────────────── determinism ─────────────────

def _self_test() -> bool:
    """确定性自检：同输入跑 3 次必须同输出。"""
    r1 = route("coder")
    r2 = route("coder")
    r3 = route("coder")
    return (r1.model_id == r2.model_id == r3.model_id
            and r1.score == r2.score == r3.score)


if __name__ == "__main__":
    import sys
    ok = _self_test()
    print(f"determinism self-test: {'PASS' if ok else 'FAIL'}")
    sys.exit(0 if ok else 1)
