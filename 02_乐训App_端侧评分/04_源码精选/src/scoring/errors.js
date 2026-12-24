// src/scoring/errors.js
// 乐训 v1 结构化错误清单与力度评分（ES module，浏览器/Node 通用，零第三方依赖）
//
// 评分与错误均为确定性数学（无随机、可复现）。
// 共享约定（见 architecture-v1.md §6）：时间戳统一为秒；
//   ErrorItem = { time:number, type:"timing"|"miss"|"extra"|"dynamics",
//                 magnitudeMs:number|null, direction:"early"|"late"|"louder"|"softer"|"none" }
//   magnitudeMs 语义随 type：timing→偏差毫秒(绝对值)；dynamics→归一化幅度(0–1)；其余 null。

function clamp(x, lo, hi) {
  return Math.max(lo, Math.min(hi, x));
}

// 均值与标准差（总体）
function meanStd(arr) {
  const n = arr.length || 1;
  let m = 0;
  for (const v of arr) m += v;
  m /= n;
  let v = 0;
  for (const x of arr) v += (x - m) * (x - m);
  return { mean: m, std: Math.sqrt(v / n) };
}

// 力度维度评分（0–100）：v1 仅评「段落内响度一致性」组分
//   onsetLoudness: 每个 onset 的相对响度（0–1，按本段最大 RMS 归一化）
//   consistency_k: 一致性系数（越大越严格），默认 1.5
//   expected: v1 不传（目标吻合度组分B 留待曲库具备力度标记后启用）
export function dynamicsScore(onsetLoudness = [], opts = {}) {
  if (!Array.isArray(onsetLoudness) || onsetLoudness.length === 0) return 0;
  const k = typeof opts.consistency_k === "number" ? opts.consistency_k : 1.5;
  const { mean, std } = meanStd(onsetLoudness);
  if (mean <= 1e-6) return 0; // 整体静音，无法评估
  const cv = std / mean; // 变异系数（归一化标准差）
  // 分值 = 100 - k * cv * 100（cv=0.1 即 10% 起伏 → 扣分 15 → 85 分）
  return clamp(100 - k * cv * 100, 0, 100);
}

// 构建结构化错误清单
//   grid: 期望节拍网格（秒，升序）
//   onsets: 检测到的起音时刻（秒，升序）
//   onsetLoudness: 每个 onset 的相对响度（0–1，可选）
//   toleranceMs: 跟拍容差（毫秒），用于 timing/miss 判定
//   dynamicsRef: v1 不传（目标吻合度留待后续）
export function buildErrors({ grid = [], onsets = [], onsetLoudness = [], toleranceMs = 40, dynamicsRef } = {}) {
  const errors = [];
  const tolerance = toleranceMs / 1000;
  const used = new Array(onsets.length).fill(false);

  // 1) timing / miss：以网格点为基准，找最近 onset
  for (const g of grid) {
    let best = -1;
    let bestMs = Infinity;
    for (let i = 0; i < onsets.length; i++) {
      const e = Math.abs(onsets[i] - g) * 1000;
      if (e < bestMs) {
        bestMs = e;
        best = i;
      }
    }
    if (best >= 0 && bestMs <= toleranceMs) {
      // 命中：记 timing 偏差（早/晚）
      used[best] = true;
      const dir = onsets[best] < g ? "early" : "late";
      errors.push({
        time: onsets[best],
        type: "timing",
        magnitudeMs: Math.round(bestMs * 10) / 10,
        direction: dir,
      });
    } else {
      // 网格点附近无命中 onset → 漏拍
      errors.push({ time: g, type: "miss", magnitudeMs: null, direction: "none" });
    }
  }

  // 2) extra：未被任何网格点命中的 onset（多拍/误触发）
  for (let i = 0; i < onsets.length; i++) {
    if (!used[i]) {
      errors.push({ time: onsets[i], type: "extra", magnitudeMs: null, direction: "none" });
    }
  }

  // 3) dynamics：段落内响度不一致（相对均值偏离过大）
  //    仅当提供 onsetLoudness 时启用；v1 不接预期吻合度，以段落均值作参考。
  if (onsetLoudness && onsetLoudness.length) {
    const { mean } = meanStd(onsetLoudness);
    const ref = typeof dynamicsRef === "number" ? dynamicsRef : mean;
    const DYN_DEV = 0.15; // 归一化幅度偏离阈值（>15% 记为力度错误）
    for (let i = 0; i < onsets.length; i++) {
      const dev = onsetLoudness[i] - ref;
      if (Math.abs(dev) > DYN_DEV) {
        errors.push({
          time: onsets[i],
          type: "dynamics",
          magnitudeMs: Math.round(Math.abs(dev) * 1000) / 1000, // 归一化幅度（0–1）
          direction: dev > 0 ? "louder" : "softer",
        });
      }
    }
  }

  // 按时间升序，便于时间轴与时间窗回放
  errors.sort((a, b) => a.time - b.time);
  return errors;
}
