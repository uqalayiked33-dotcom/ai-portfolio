// src/scoring/rhythm.js
// 乐训 scoring-evaluation 节奏评分与模板评语（ES module，浏览器/Node 通用，零第三方依赖）
//
// PLAN §5：评分层为确定性数学（onset 时差 ms → 分数），纯本地无网络请求。
// v1：打击乐四维（节奏/速度/完整性/力度）；pitch 恒为 null 且不计入 total；
//      结构化错误清单 errors 供评语、时间轴标注与成绩回传使用。
//
// 主函数 scoreRhythm(input) → {
//   dimensions: { rhythm, speed, completeness, dynamics, pitch:null },
//   total, comment, plan, errors[]
// }

import { dynamicsScore, buildErrors } from "./errors.js";

// 默认权重（与 data/weights.json 保持一致，保证浏览器端/离线无需读取文件也可运行）
// 打击乐（v1）：节奏 .40 / 速度 .25 / 完整性 .20 / 力度 .15（四权重和=1，直接加权和）
const DEFAULT_PERCUSSION = {
  rhythm: { weight: 0.4, tolerance_ms: 40, penalty_per_ms: 1 },
  tempo: { weight: 0.25, k: 2 },
  completeness: { weight: 0.2, window_ms: 40 },
  dynamics: { weight: 0.15, consistency_k: 1.5 },
};

// 管乐（后续版本预留）：音准 .30 / 节奏 .30 / 速度 .20 / 完整性 .20
const DEFAULT_PITCHED = {
  pitch: { weight: 0.3, full_score_threshold: 5, penalty_per_unit: 4 },
  rhythm: { weight: 0.3, tolerance_ms: 40, penalty_per_ms: 1 },
  tempo: { weight: 0.2, k: 2 },
  completeness: { weight: 0.2, window_ms: 40 },
};

// 维度中文名（评语/计划用）
const DIM_LABEL = {
  rhythm: "节奏跟拍",
  speed: "速度稳定",
  completeness: "演奏完整",
  dynamics: "力度一致",
  pitch: "音准",
};

function clamp(x, lo, hi) {
  return Math.max(lo, Math.min(hi, x));
}

// 由 metronome 的 BPM / beatsPerBar 推出期望节拍网格（秒）
export function buildGrid({ bpm, beatsPerBar, duration, startTime = 0 }) {
  if (!bpm || bpm <= 0) throw new Error("buildGrid: bpm 必须为正");
  if (!duration || duration <= 0) throw new Error("buildGrid: duration 必须为正");
  const secPerBeat = 60.0 / bpm;
  const grid = [];
  let t = startTime;
  while (t <= duration + 1e-9) {
    grid.push(t);
    t += secPerBeat;
  }
  return grid;
}

// 合并权重配置：Node 下可传入 weights.json 路径读取；浏览器端请在调用方读取后传入 weights 对象。
// 支持按乐器类型（percussion / pitched）读取对应权重表。
export async function loadWeights(path, type = "percussion") {
  if (path && typeof process !== "undefined" && process.versions?.node) {
    const { createRequire } = await import("node:module");
    const require = createRequire(import.meta.url);
    const { readFileSync } = require("node:fs");
    const raw = JSON.parse(readFileSync(path, "utf8"));
    const it = raw.instrumentTypes?.[type] || raw.instrumentTypes?.percussion;
    const dims = (it && it.dimensions) || {};
    const base = {};
    for (const [k, cfg] of Object.entries(dims)) {
      base[k] = { ...cfg };
    }
    return base;
  }
  // 浏览器端无文件读取：按类型回退默认权重
  const def = type === "pitched" ? DEFAULT_PITCHED : DEFAULT_PERCUSSION;
  return JSON.parse(JSON.stringify(def));
}

function resolveWeights(weights, instrumentType) {
  if (weights && typeof weights === "object") return weights;
  return instrumentType === "pitched"
    ? JSON.parse(JSON.stringify(DEFAULT_PITCHED))
    : JSON.parse(JSON.stringify(DEFAULT_PERCUSSION));
}

// 计算跟拍 RMS 误差（ms）：每个网格点取最近 onset 的时差
function rhythmRmsMs(grid, onsets) {
  if (!onsets.length) return Infinity;
  let sumSq = 0;
  for (const g of grid) {
    let best = Infinity;
    for (const o of onsets) {
      const e = Math.abs(o - g) * 1000;
      if (e < best) best = e;
    }
    sumSq += best * best;
  }
  return Math.sqrt(sumSq / grid.length);
}

// 完整性：网格点 window 内命中数 / 网格点数
function completenessScore(grid, onsets, windowMs) {
  if (!grid.length) return 0;
  const win = windowMs / 1000;
  let hits = 0;
  for (const g of grid) {
    for (const o of onsets) {
      if (Math.abs(o - g) <= win) {
        hits++;
        break;
      }
    }
  }
  return clamp((100 * hits) / grid.length, 0, 100);
}

// 速度稳定性：相邻 onset 间隔推算瞬时 BPM 的标准差
function tempoScore(onsets, k) {
  if (onsets.length < 2) return 0;
  const sorted = [...onsets].sort((a, b) => a - b);
  const bpms = [];
  for (let i = 1; i < sorted.length; i++) {
    const interval = sorted[i] - sorted[i - 1];
    if (interval > 0.2 && interval < 2.0) {
      bpms.push(60 / interval);
    }
  }
  if (bpms.length < 2) return 0;
  const mean = bpms.reduce((a, b) => a + b, 0) / bpms.length;
  const variance =
    bpms.reduce((a, b) => a + (b - mean) * (b - mean), 0) / bpms.length;
  const std = Math.sqrt(variance);
  return clamp(100 - std * k, 0, 100);
}

// 按小节汇总跟拍误差与覆盖，供评语引用具体小节
function perBarStats({ grid, onsets, beatsPerBar, tolerance }) {
  const bars = Math.max(1, Math.ceil(grid.length / beatsPerBar));
  const out = [];
  for (let b = 0; b < bars; b++) {
    const start = b * beatsPerBar;
    const end = Math.min(grid.length, start + beatsPerBar);
    let errSum = 0, errN = 0, hit = 0, earlyN = 0, lateN = 0;
    for (let i = start; i < end; i++) {
      const g = grid[i];
      let best = Infinity;
      for (const o of onsets) {
        const e = Math.abs(o - g) * 1000;
        if (e < best) best = e;
      }
      if (best <= tolerance) hit++;
      if (isFinite(best)) {
        errSum += best;
        errN++;
        if (best > tolerance) {
          // 找最近 onset 判定早/晚
          let bo = null, be = Infinity;
          for (const o of onsets) {
            const e = Math.abs(o - g) * 1000;
            if (e < be) { be = e; bo = o; }
          }
          if (bo != null) { if (bo < g) earlyN++; else lateN++; }
        }
      }
    }
    const avg = errN ? errSum / errN : Infinity;
    const cov = end > start ? hit / (end - start) : 0;
    out.push({ bar: b + 1, avgErrMs: avg, coverage: cov, earlyN, lateN });
  }
  return out;
}

// 模板评语：先扬后抑，引用具体小节/时间段，符合设计要求 §6 红线
function buildComment({ grid, onsets, beatsPerBar, tolerance, rhythmMs, rhythmScore, speedScore, completenessScore, dynamicsScore, instrumentType, errors }) {
  const scores = [
    { key: "rhythm", score: rhythmScore },
    { key: "speed", score: speedScore },
    { key: "completeness", score: completenessScore },
  ];
  if (instrumentType !== "pitched") scores.push({ key: "dynamics", score: dynamicsScore });
  const valid = scores.filter((s) => Number.isFinite(s.score));

  // 先扬：最高分维度
  const lines = [];
  const best = valid.slice().sort((a, b) => b.score - a.score)[0];
  if (best) {
    lines.push(`做得好：${DIM_LABEL[best.key]}较稳（${best.score.toFixed(0)}/100），保持即可。`);
  }

  // 后抑：按「权重 × 失分」排序，最多 3 条，引用具体位置
  const rhythmCfgW = 0.4, compCfgW = 0.2, dynCfgW = instrumentType === "pitched" ? 0 : 0.15;
  const issues = [];

  const bars = perBarStats({ grid, onsets, beatsPerBar, tolerance });
  const badBars = bars.filter((p) => p.avgErrMs > tolerance || p.coverage < 0.5);
  if (badBars.length) {
    const worst = badBars.slice().sort((a, b) => b.avgErrMs - a.avgErrMs)[0];
    const dirTxt = worst.earlyN >= worst.lateN ? "多为抢拍（偏早）" : "多为拖拍（偏晚）";
    const errTxt = isFinite(worst.avgErrMs) ? `${worst.avgErrMs.toFixed(0)}ms` : "缺失";
    issues.push({
      priority: rhythmCfgW * (worst.avgErrMs > tolerance ? worst.avgErrMs / 100 : 0.5),
      text:
        `第${worst.bar}小节跟拍偏差约 ${errTxt}（${dirTxt}）` +
        (badBars.length > 1 ? `，另第 ${badBars.map((b) => b.bar).join("、")} 小节亦需关注` : "") + "。",
    });
  }

  if (completenessScore < 70) {
    const missN = errors.filter((e) => e.type === "miss").length;
    const extraN = errors.filter((e) => e.type === "extra").length;
    issues.push({
      priority: compCfgW * (100 - completenessScore) / 100,
      text: `完整性仅 ${completenessScore.toFixed(0)}/100（漏拍 ${missN} 处、多拍 ${extraN} 处），需确保每小节起音落入网格。`,
    });
  }

  if (instrumentType !== "pitched" && Number.isFinite(dynamicsScore) && dynamicsScore < 80) {
    const dynErrs = errors.filter((e) => e.type === "dynamics");
    if (dynErrs.length) {
      const t0 = dynErrs[0].time, t1 = dynErrs[dynErrs.length - 1].time;
      const range = Math.abs(t1 - t0) > 0.05 ? `在 ${t0.toFixed(1)}s~${t1.toFixed(1)}s 段` : `约 ${t0.toFixed(1)}s 处`;
      issues.push({
        priority: dynCfgW * (100 - dynamicsScore) / 100,
        text: `力度一致仅 ${dynamicsScore.toFixed(0)}/100，${range}力度起伏不均（忽强忽弱），建议用相同发力控制强弱。`,
      });
    }
  }

  if (speedScore < 70) {
    issues.push({
      priority: 0.25 * (100 - speedScore) / 100,
      text: `速度稳定仅 ${speedScore.toFixed(0)}/100，演奏忽快忽慢，需用节拍器监听漂移。`,
    });
  }

  issues.sort((a, b) => b.priority - a.priority);
  if (issues.length === 0) {
    lines.push("各维度表现稳定，按当前方式坚持练习即可。");
  } else {
    const top = issues.slice(0, 3).map((i) => i.text);
    lines.push("主要问题（按失分权重）：" + top.join(""));
  }

  return lines.join("");
}

// 依据最弱维度生成可执行训练计划（引用具体动作/速度）
function buildPlan({ rhythmScore, speedScore, completenessScore, dynamicsScore, pitchScore, instrumentType }) {
  const dims = [
    { key: "rhythm", score: rhythmScore },
    { key: "speed", score: speedScore },
    { key: "completeness", score: completenessScore },
  ];
  if (instrumentType === "pitched" && Number.isFinite(pitchScore)) {
    dims.push({ key: "pitch", score: pitchScore }); // 管乐：仅在有有效音准分时纳入最弱维度排序
  } else if (instrumentType !== "pitched") {
    dims.push({ key: "dynamics", score: dynamicsScore });
  }
  dims.sort((a, b) => a.score - b.score);
  const weakest = dims[0];
  const tips = {
    "节奏跟拍": "用节拍器从 0.7× 速度慢练，每拍主动对齐，连续 3 遍误差 <25ms 后每次提速 10 BPM。",
    "速度稳定": "固定同一 BPM 连续演奏 4 小节以上，用节拍器监听漂移，避免忽快忽慢。",
    "演奏完整": "分段练习，确保每小节起音都落入网格，先求全再求准。",
    "力度一致": "以相同发力动作重复击打，对照时间轴上标注的忽强/忽弱点，逐段把响度差控制在 15% 内。",
    "音准": "以慢速对准目标音，用调音器/钢琴核对基准音高；偏差 >25 cents 的段落单独抽出，从 60 BPM 慢练，连续 3 遍误差 <15 cents 后再提速。",
  };
  const lines = [
    `建议优先强化「${DIM_LABEL[weakest.key]}」（当前 ${weakest.score.toFixed(0)}/100）：${tips[DIM_LABEL[weakest.key]]}`,
  ];
  // 若力度维度也是弱项（打击乐），补充针对性条目（最多两条建议）
  if (instrumentType !== "pitched" && weakest.key !== "dynamics" && Number.isFinite(dynamicsScore) && dynamicsScore < 80) {
    lines.push(`力度维度（${dynamicsScore.toFixed(0)}/100）亦偏弱：${tips["力度一致"]}`);
  }
  lines.push("其余维度维持日常跟踪练习。");
  return lines.join("");
}

export function scoreRhythm(input) {
  const {
    onsets,
    onsetLoudness,
    grid: gridInput,
    bpm,
    beatsPerBar = 4,
    duration,
    startTime = 0,
    instrumentType = "percussion",
    weights,
  } = input;

  if (!Array.isArray(onsets)) throw new Error("scoreRhythm: onsets 必须为数组");

  const W = resolveWeights(weights, instrumentType);
  const rhythmCfg = W.rhythm || { weight: 0.4, tolerance_ms: 40, penalty_per_ms: 1 };
  const tempoCfg = W.tempo || { weight: 0.25, k: 2 };
  const compCfg = W.completeness || { weight: 0.2, window_ms: 40 };
  const dynCfg = W.dynamics || { weight: 0.15, consistency_k: 1.5 };

  const grid =
    gridInput ||
    buildGrid({ bpm, beatsPerBar, duration, startTime });

  const tolerance = rhythmCfg.tolerance_ms ?? 40;

  const rhythmMs = rhythmRmsMs(grid, onsets);
  const rhythmScore = isFinite(rhythmMs)
    ? clamp(100 - Math.max(0, rhythmMs - tolerance) * (rhythmCfg.penalty_per_ms ?? 1), 0, 100)
    : 0;

  const compScore = completenessScore(grid, onsets, compCfg.window_ms ?? tolerance);
  const speedScore = tempoScore(onsets, tempoCfg.k ?? 2);

  // 力度维度：打击乐评段落内响度一致性；管乐 v1 为 null（留待音准双管线）。
  const dynScore =
    instrumentType === "pitched"
      ? null
      : dynamicsScore(onsetLoudness || [], { consistency_k: dynCfg.consistency_k ?? 1.5 });

  // 音准：v1 仅打击乐不评（pitch 恒 null）；pitched 路径支持直接传入数值分，
  // 或传入 detectPitch 返回的 { centsOff, confidence } 对象自动换算为 0–100 分。
  // 无有效单音时为 null，后续聚合优雅降级按三维度归一化。
  const pitchCfg = W.pitch || { weight: 0.3, full_score_threshold: 5, penalty_per_unit: 4 };
  let pitchRaw = null;
  if (instrumentType === "pitched") {
    if (typeof input.pitch === "number" && Number.isFinite(input.pitch)) {
      pitchRaw = clamp(input.pitch, 0, 100);
    } else if (
      input.pitch &&
      typeof input.pitch === "object" &&
      typeof input.pitch.centsOff === "number" &&
      Number.isFinite(input.pitch.centsOff)
    ) {
      const fullThr = pitchCfg.full_score_threshold ?? 5;
      const pen = pitchCfg.penalty_per_unit ?? 4;
      pitchRaw = clamp(100 - Math.max(0, Math.abs(input.pitch.centsOff) - fullThr) * pen, 0, 100);
    }
  }
  const dimPitch = pitchRaw == null ? null : Math.round(pitchRaw);

  // 结构化错误清单
  const errors = buildErrors({
    grid,
    onsets,
    onsetLoudness: onsetLoudness || [],
    toleranceMs: tolerance,
  });

  const comment = buildComment({
    grid,
    onsets,
    beatsPerBar,
    tolerance,
    rhythmMs,
    rhythmScore,
    speedScore,
    completenessScore: compScore,
    dynamicsScore: dynScore,
    instrumentType,
    errors,
  });
  const plan = buildPlan({
    rhythmScore,
    speedScore,
    completenessScore: compScore,
    dynamicsScore: dynScore,
    pitchScore: dimPitch,
    instrumentType,
  });

  // 先算各维度的「整型分」：展示与聚合统一使用已取整值，
  // 避免 total 与展示维度偶尔差 1 分（Bug①：dims{0,62,15,53} 加权和=26，旧逻辑误报 27）。
  const dimRhythm = Math.round(rhythmScore);
  const dimSpeed = Math.round(speedScore);
  const dimCompleteness = Math.round(compScore);
  const dimDynamics = dynScore == null ? null : Math.round(dynScore);

  // 聚合：total 必须基于「已取整」的维度分，按当前乐器类型权重加权求和。
  // 各类型权重和 = 1，直接加权和即可，不必再除。
  let total;
  if (instrumentType === "pitched") {
    if (dimPitch != null) {
      // 音准 .30 / 节奏 .30 / 速度 .20 / 完整性 .20（dynamics 不评、置 null）
      total = Math.round(
        dimPitch * (pitchCfg.weight ?? 0.3) +
          dimRhythm * (W.rhythm?.weight ?? 0.3) +
          dimSpeed * (W.tempo?.weight ?? 0.2) +
          dimCompleteness * (W.completeness?.weight ?? 0.2)
      );
    } else {
      // 无有效单音：优雅降级按三已评维度（节奏/速度/完整性）权重归一化
      const wR = W.rhythm?.weight ?? 0.3;
      const wS = W.tempo?.weight ?? 0.2;
      const wC = W.completeness?.weight ?? 0.2;
      const wSum = wR + wS + wC;
      total = Math.round(
        (dimRhythm * wR + dimSpeed * wS + dimCompleteness * wC) / (wSum > 0 ? wSum : 1)
      );
    }
  } else {
    // 节奏 .40 / 速度 .25 / 完整性 .20 / 力度 .15（四维权重和 = 1）
    total = Math.round(
      dimRhythm * (W.rhythm?.weight ?? 0.4) +
        dimSpeed * (W.tempo?.weight ?? 0.25) +
        dimCompleteness * (W.completeness?.weight ?? 0.2) +
        dimDynamics * (W.dynamics?.weight ?? 0.15)
    );
  }

  return {
    dimensions: {
      rhythm: dimRhythm,
      speed: dimSpeed,
      completeness: dimCompleteness,
      dynamics: dimDynamics,
      pitch: dimPitch,
    },
    total,
    comment,
    plan,
    errors,
  };
}

export { dynamicsScore, buildErrors };
export const SCHEMA_VERSION = 2;
