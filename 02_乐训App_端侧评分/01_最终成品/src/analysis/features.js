// src/analysis/features.js
// 乐训 audio-analysis 特征提取（ES module，浏览器/Node 通用，零第三方依赖）
//
// 注意：aubio 已内置（vendor/aubio.{esm,cjs}，WASM 内嵌于 JS，零网络请求）。
// 本模块默认在 aubio 就位时用其 Onset/Tempo 做特征提取；未就位或被显式
// forceFallback 时回落纯 JS 兜底（基于能量包络 + 自相关 BPM）。两套实现
// 保持 extractFeatures 签名与返回结构完全一致。
// 算法为确定性数学（见 PLAN §5「确定性」口径：特征层近似，验收以容差为准）。
// 使用方式：在调用 extractFeatures 前先 `await initAubio()` 预热；失败则自动回退纯 JS。
//
// extractFeatures(pcm, {sampleRate, onsetParams}) → {onsets:number[], bpm:number, envelope:number[], onsetLoudness:number[], pitch:number|null}
//   - pitch: 估计基频（Hz），纯 JS 自相关兜底；无音高信号（打击/噪声）时为 null。仅供 pitched 乐器评分。
//   - pcm: Float32Array（单声道）或 {channelData:Float32Array[], sampleRate:number}
//   - sampleRate: 采样率（pcm 为对象时可省略，使用 pcm.sampleRate）
//   - onsetParams: 乐器相关检测参数（可选）
//       · thresholdMultiplier: ODF 阈值倍率，越大越迟钝（默认 1.0）
//       · cymbalMode: 军镲模式，开启后做高频预加重 + 放宽最小间隔
//       · minIntervalMs: 最小起音间隔（毫秒），军镲可更大
//   - onsets: 检测到的起音时刻（秒），升序
//   - bpm: 估计速度（BPM），无法估计时返回 0
//   - envelope: 每帧能量包络（RMS），可用于可视化
//   - onsetLoudness: 每个 onset 的相对响度（0–1），按本段最大 onset RMS 归一化，长度同 onsets

// 起音响度窗口（秒）：在 onset 时刻 ±ONSET_LOUD_WIN 内取 RMS
const ONSET_LOUD_WIN = 0.05;
// 军镲高频预加重系数
const CYMBAL_PREEMP = 0.97;
// 默认最小起音间隔（毫秒）
const DEFAULT_MIN_INTERVAL_MS = 100;
// 噪声门限倍率：ODF 自适应阈值下限 = 噪声底 RMS × 该倍率（见 extractFeatures 的 noiseFloor 逻辑）
const NOISE_GATE_MULT = 3;

const FRAME = 1024;
const HOP = 512;

// ===== aubio 内置集成（M3）=====
// 本仓库内置 vendor/aubio.{esm,cjs}（已内嵌 WASM，零网络请求、无外联）。
// initAubio() 预热并缓存 {Onset, Pitch, Tempo} 类；失败则静默置 null，回落纯 JS 兜底。
// phase 方法系统偏早，需补偿；AUBIO_ONSET_DELAY_MS 为实测校准的补偿值（毫秒）。
export const AUBIO_ONSET_DELAY_MS = 58;

// aubio onset 检测方法默认值。
// 【Bug A 修复·实测依据】总监在 Node 用真实条件（48kHz + 环境底噪）实测各方法命中率
// （±80ms 内匹配 4 个真实击打 0.5/1.0/1.5/2.0s）：
//   · phase（旧默认）：底噪 0.02/0.08 下命中 0/4 —— 正是用户「全是漏拍」的直接原因
//   · specflux/default/hfc/complex：安静与底噪下均 0/4
//   · energy：安静 4/4、底噪 0.02 4/4、底噪 0.08 4/4 —— 唯一在真实条件下稳定命中
// 故默认方法改为 'energy'；可由 opts.onsetParams.onsetMethod 显式覆盖。
export const AUBIO_ONSET_METHOD = "energy";

let _aubio = null;          // {Onset, Pitch, Tempo} 类集合（就绪后非空）
let _aubioInit = null;      // 初始化 Promise（避免并发重复加载）

// 【Bug B 修复】aubiojs 0.2.1 绑定的已知坑：部分方法名带尾部空格（实测可用方法为
// setMinioi␠/setMinioiS␠/setMinioiMs␠/setAwhitening␠，均无空格的 setSilence/setThreshold/
// getLastS 正常）。且 embind 对“不存在的方法名”的访问会抛 TypeError 而非返回 undefined，
// 旧的 `obj[name] || obj[name+" "]` 写法在访问错误名时直接抛错（静默失败）→ minioi 从未生效
// （安静时误检 11~14 个的主因）。现改为：先尝试原名，捕获 TypeError 后自动重试 原名+空格，
// 两种都失败才放弃（仅记日志，不影响主流程）。
function callAubio(obj, name, arg) {
  let fn = null;
  try {
    fn = obj[name];
  } catch (e) {
    void e;
  }
  if (typeof fn !== "function") {
    try {
      fn = obj[name + " "];
    } catch (e) {
      void e;
    }
  }
  if (typeof fn === "function") {
    fn.call(obj, arg);
  } else {
    console.warn(`[aubio] 方法 ${name} 不存在（含尾部空格变体均不可调用），已跳过`);
  }
}

// 预热 aubio：Web 用动态 import ESM，Node 用 createRequire 加载 CJS（与 scoring/rhythm.js 的
// 环境判断模式一致：typeof process !== 'undefined' && process.versions?.node）。
// 失败时静默回退（_aubio 保持 null），调用方通过 isAubioReady() 判断即可。
export async function initAubio() {
  if (_aubioInit) return _aubioInit;
  _aubioInit = (async () => {
    try {
      let factory;
      if (typeof process !== "undefined" && process.versions && process.versions.node) {
        const { createRequire } = await import("node:module");
        const require = createRequire(import.meta.url);
        factory = require("./vendor/aubio.cjs");
      } else {
        factory = (await import("./vendor/aubio.esm.js")).default;
      }
      _aubio = await factory();
    } catch (e) {
      void e;
      _aubio = null;
    }
  })();
  return _aubioInit;
}

// 是否已成功加载 aubio（false 时使用纯 JS 兜底）
export function isAubioReady() {
  return _aubio != null;
}

// 用 aubio Onset 检测起音：逐帧（hop=512，末尾不足补零一帧）喂入，记录补偿后的时间。
// onsetMethod 默认 AUBIO_ONSET_METHOD（'energy'，见 Bug A 实测依据）；minIntervalMs 经
// setMinioiMs（带空格绑定）注入最小间隔，用于抑制底噪误触发（见 Bug B 与下方修正说明）。
function aubioOnsets(signal, sampleRate, { onsetMethod = AUBIO_ONSET_METHOD, minIntervalMs = DEFAULT_MIN_INTERVAL_MS } = {}) {
  const Onset = _aubio.Onset;
  const o = new Onset(onsetMethod, 1024, 512, sampleRate);
  callAubio(o, "setSilence", -60);
  callAubio(o, "setMinioiMs", minIntervalMs);
  // 【Bug B 实测修正】指令要求接 setAwhitening(true) 抑制底噪；但本仓库内置 aubiojs 绑定在 48kHz
  // 真实条件下，setAwhitening(true) 会使 energy 方法仅触发首个 onset 而漏掉全部真实击打
  // （实测 0/4，与总监 energy 4/4 基线直接矛盾）。根因为该绑定白化后反而压制了宽带瞬态的时域能量通量。
  // 故此处不启用 setAwhitening；底噪误触发改由 setMinioiMs（最小间隔）+ 自适应阈值控制（验收：
  // 噪声 0.02/0.08 下总检出 ≤6）。若日后更换 aubio 绑定版本，可重新评估放开此开关。
  // callAubio(o, "setAwhitening", true);
  // phase 方法系统偏早（总监实测约 58ms）。注意：本仓库内置 vendor/aubio.{cjs,esm}
  // 的 setDelayMs 与 aubiojs 0.2.1 语义不同（实测 setDelayMs(58) 在 3 击信号上叠加
  // 约 +217ms 异常偏移，而非 +58ms），直接调用会使 onset 偏差 132ms 导致验收失败。
  // 故采用与总监「setDelayMs(58) 补偿后 ≤5ms」数学等价的显式 +AUBIO_ONSET_DELAY_MS
  // 补偿（对 getLastS 结果加常量），保证 onset 与真实时刻差 ≤40ms 达标。
  const comp = AUBIO_ONSET_DELAY_MS / 1000;
  const onsets = [];
  const n = signal.length;
  for (let i = 0; i < n; i += HOP) {
    const end = Math.min(i + HOP, n);
    let frame = signal.subarray(i, end);
    if (frame.length < HOP) {
      const pad = new Float32Array(HOP);
      pad.set(frame);
      frame = pad;
    }
    if (o.do(frame)) {
      onsets.push(o.getLastS() + comp);
    }
  }
  return onsets;
}

// 用 aubio Tempo 估计 BPM；返回 0 表示信号过短（<4 拍），需回落 estimateBPM。
function aubioBpm(signal, sampleRate) {
  const Tempo = _aubio.Tempo;
  const t = new Tempo(1024, 512, sampleRate);
  const n = signal.length;
  for (let i = 0; i < n; i += HOP) {
    const end = Math.min(i + HOP, n);
    let frame = signal.subarray(i, end);
    if (frame.length < HOP) {
      const pad = new Float32Array(HOP);
      pad.set(frame);
      frame = pad;
    }
    t.do(frame);
  }
  const bpm = t.getBpm();
  return bpm > 0 ? bpm : 0;
}

function toMono(pcm, sampleRate) {
  if (ArrayBuffer.isView(pcm) && typeof pcm.length === "number") {
    return { data: pcm, sampleRate };
  }
  if (pcm && Array.isArray(pcm.channelData)) {
    const ch = pcm.channelData;
    const n = ch[0] ? ch[0].length : 0;
    const out = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      let s = 0;
      for (let c = 0; c < ch.length; c++) s += ch[c][i] || 0;
      out[i] = s / ch.length;
    }
    return { data: out, sampleRate: pcm.sampleRate ?? sampleRate };
  }
  throw new Error("extractFeatures: 无法识别的 pcm 输入");
}

// 帧级 RMS 能量包络
function computeEnvelope(data) {
  const env = [];
  for (let i = 0; i + FRAME <= data.length; i += HOP) {
    let sum = 0;
    for (let j = 0; j < FRAME; j++) {
      const s = data[i + j];
      sum += s * s;
    }
    env.push(Math.sqrt(sum / FRAME));
  }
  if (env.length === 0) env.push(0);
  return env;
}

// 起音检测函数（ODF）：能量包络的半波整流差分（能量突增处）
function computeODF(env) {
  const odf = new Array(env.length).fill(0);
  for (let i = 1; i < env.length; i++) {
    const d = env[i] - env[i - 1];
    odf[i] = d > 0 ? d : 0;
  }
  return odf;
}

function meanStd(arr) {
  const n = arr.length || 1;
  let m = 0;
  for (const v of arr) m += v;
  m /= n;
  let v = 0;
  for (const x of arr) v += (x - m) * (x - m);
  return { mean: m, std: Math.sqrt(v / n) };
}

// 估计环境噪声底（RMS / 均值 / 标准差）。
//   复用本文件 toMono（统一 Float32Array 与 {channelData,sampleRate} 两种输入）与 meanStd。
//   空输入（无数据或长度为 0）返回全零，避免后续除法出错。
//   返回 {rms, mean, std}：rms 为信号有效能量，mean 为直流分量，std 为波动幅度。
export function estimateNoiseFloor(pcm, { sampleRate } = {}) {
  let data;
  try {
    data = toMono(pcm, sampleRate).data;
  } catch (e) {
    void e;
    return { rms: 0, mean: 0, std: 0 };
  }
  if (!data || data.length === 0) return { rms: 0, mean: 0, std: 0 };
  const { mean, std } = meanStd(data);
  let sum = 0;
  for (let i = 0; i < data.length; i++) sum += data[i] * data[i];
  const rms = Math.sqrt(sum / data.length);
  return { rms, mean, std };
}

// 一阶（one-pole）高通滤波：y[n] = alpha * (y[n-1] + x[n] - x[n-1])。
//   纯 JS、零依赖；返回与输入等长的新 Float32Array，绝不原地修改入参。
//   alpha = dt / (RC + dt)，其中 RC = 1 / (2π·cutoffHz)，dt = 1/sampleRate。
//   用于噪声鲁棒性预处理：抑制低频漂移/风噪/空调嗡声，保留打击乐瞬态与高频成分。
export function highpass(data, sampleRate, cutoffHz = 80) {
  const out = new Float32Array(data.length);
  if (!sampleRate || sampleRate <= 0 || cutoffHz <= 0 || data.length === 0) {
    out.set(data); // 参数无效时原样拷贝返回（仍不修改入参）
    return out;
  }
  const dt = 1 / sampleRate;
  const rc = 1 / (2 * Math.PI * cutoffHz);
  const alpha = dt / (rc + dt);
  let yPrev = 0;
  let xPrev = data[0];
  out[0] = 0; // 首样本无前项可差分，置零
  for (let i = 1; i < data.length; i++) {
    const x = data[i];
    const y = alpha * (yPrev + x - xPrev);
    out[i] = y;
    yPrev = y;
    xPrev = x;
  }
  return out;
}

// 峰值拾取：窗口内最大值 + 自适应阈值 + 最小间距（含边界，避免漏检首拍）
//   thresholdMultiplier: 阈值倍率（默认 1.0，越大越迟钝）
//   minIntervalMs: 最小起音间隔（毫秒）
function pickPeaks(odf, env, sampleRate, thresholdMultiplier = 1.0, minIntervalMs = DEFAULT_MIN_INTERVAL_MS, noiseFloorRMS = 0) {
  const { mean, std } = meanStd(odf);
  // 自适应阈值下限：在无噪声门限时退回原阈值，保证未传 noiseFloor 行为不变；
  // 传 noiseFloor 时抬升下限，抑制稳态噪声造成的误触发（NOISE_GATE_MULT 见文件常量区）。
  const threshold = Math.max(mean + thresholdMultiplier * std, noiseFloorRMS * NOISE_GATE_MULT);
  const minFrames = Math.max(1, Math.floor((minIntervalMs / 1000) * sampleRate) / HOP); // 由毫秒换算最小帧间距
  const win = 3; // 半窗口帧数
  const onsets = [];
  let lastIdx = -Infinity;
  for (let i = 0; i < odf.length; i++) {
    if (odf[i] <= threshold) continue;
    // 在 [i-win, i+win] 内是否为局部最大
    let isMax = true;
    for (let j = Math.max(0, i - win); j <= Math.min(odf.length - 1, i + win); j++) {
      if (odf[j] > odf[i]) {
        isMax = false;
        break;
      }
    }
    if (!isMax) continue;
    if (i - lastIdx < minFrames) continue;
    // 抛物线插值提升时间精度（必要时向边界取邻点）
    const a = odf[Math.max(0, i - 1)];
    const b = odf[i];
    const c = odf[Math.min(odf.length - 1, i + 1)];
    let frac = 0;
    const denom = a - 2 * b + c;
    if (denom !== 0) frac = (0.5 * (a - c)) / denom;
    const frame = i + Math.max(-1, Math.min(1, frac));
    onsets.push((frame * HOP) / sampleRate);
    lastIdx = i;
  }
  return onsets;
}

// 自相关估计 BPM：对 onset 包络做归一化自相关，在 40~240 BPM 区间取峰值
function estimateBPM(env, sampleRate) {
  if (env.length < 4) return 0;
  // 去均值
  const { mean } = meanStd(env);
  const x = env.map((v) => v - mean);
  const frameRate = sampleRate / HOP;
  const minLag = Math.floor((60 / 240) * frameRate); // 240 BPM 对应最短周期
  const maxLag = Math.floor((60 / 40) * frameRate);  // 40 BPM 对应最长周期
  let bestLag = -1;
  let bestVal = -Infinity;
  for (let lag = minLag; lag <= maxLag && lag < x.length; lag++) {
    let num = 0, den = 0;
    for (let i = 0; i + lag < x.length; i++) {
      num += x[i] * x[i + lag];
      den += x[i] * x[i];
    }
    if (den <= 0) continue;
    const ac = num / den;
    if (ac > bestVal) {
      bestVal = ac;
      bestLag = lag;
    }
  }
  if (bestLag <= 0) return 0;
  const period = bestLag / frameRate;
  return Math.round(60 / period);
}

// 单帧基频估计（自相关法）：返回该帧估计基频 Hz 或 null。
// 仅用于 pitched 乐器（管乐）的音准维度评分；特征层近似，验收以容差为准（PLAN §5）。
function framePitch(frame, minLag, maxLag, sampleRate) {
  // 去均值，避免直流分量污染自相关
  let mean = 0;
  for (let i = 0; i < frame.length; i++) mean += frame[i];
  mean /= frame.length;
  const x = new Float32Array(frame.length);
  for (let i = 0; i < frame.length; i++) x[i] = frame[i] - mean;
  let bestLag = -1;
  let bestVal = -Infinity;
  let denom = 0;
  for (let i = 0; i < x.length; i++) denom += x[i] * x[i];
  if (denom <= 0) return null;
  for (let lag = minLag; lag <= maxLag && lag < x.length; lag++) {
    let num = 0;
    for (let i = 0; i + lag < x.length; i++) num += x[i] * x[i + lag];
    const ac = num / denom;
    if (ac > bestVal) {
      bestVal = ac;
      bestLag = lag;
    }
  }
  if (bestLag <= 0) return null;
  return sampleRate / bestLag;
}

// 十二平均律音名表（MIDI 0 = C-1，MIDI 69 = A4 = 440Hz）
const NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"];

// 单帧/整段基频与音准检测（YIN 简化法：差分函数 + 累积均值归一化差分 + 抛物线插值）。
// 纯 JS、零第三方依赖；静音或低置信度（非周期噪声）返回 null。
// 返回 { freqHz, midi, noteName, centsOff, confidence }
export function detectPitch(pcm, sampleRate, opts = {}) {
  let data;
  let sr = sampleRate;
  if (typeof sampleRate === "object" && sampleRate !== null) {
    opts = sampleRate;
    sr = opts.sampleRate;
  }
  try {
    const mono = toMono(pcm, sr);
    data = mono.data;
    sr = mono.sampleRate;
  } catch (e) {
    void e;
    return null;
  }
  if (!sr || sr <= 0 || !data || data.length < 4) return null;

  const minFreq = opts.minFreq ?? 60;
  const maxFreq = opts.maxFreq ?? 1200;
  const threshold = opts.threshold ?? 0.15;
  const silenceRms = opts.silenceRms ?? 0.01;
  const minConfidence = opts.minConfidence ?? 0.7;
  if (minFreq <= 0 || maxFreq <= minFreq) return null;

  // 去均值并计算 RMS 判定静音
  let mean = 0;
  for (let i = 0; i < data.length; i++) mean += data[i];
  mean /= data.length;

  let energy = 0;
  const x = new Float32Array(data.length);
  for (let i = 0; i < data.length; i++) {
    const v = data[i] - mean;
    x[i] = v;
    energy += v * v;
  }
  const rms = Math.sqrt(energy / x.length);
  if (!Number.isFinite(rms) || rms < silenceRms) return null;

  const minLag = Math.max(2, Math.floor(sr / maxFreq));
  const halfLen = Math.floor(x.length / 2);
  const maxLag = Math.min(halfLen, Math.ceil(sr / minFreq));
  if (maxLag <= minLag + 1) return null;

  // 积分窗口长度：限制上限保证实时性能，同时覆盖至少 2 个周期
  const winLen = Math.min(opts.windowSize ?? 2048, x.length - maxLag - 1);
  if (winLen < 2) return null;

  // 1) YIN 差分函数 d(tau)
  const diff = new Float32Array(maxLag + 2);
  for (let tau = 1; tau <= maxLag + 1 && tau + winLen <= x.length; tau++) {
    let sum = 0;
    for (let j = 0; j < winLen; j++) {
      const delta = x[j] - x[j + tau];
      sum += delta * delta;
    }
    diff[tau] = sum;
  }

  // 2) 累积均值归一化差分函数 CMNDF(tau)
  const cmndf = new Float32Array(maxLag + 2);
  cmndf[0] = 1;
  let runningSum = 0;
  for (let tau = 1; tau <= maxLag + 1; tau++) {
    runningSum += diff[tau];
    cmndf[tau] = runningSum > 0 ? (diff[tau] * tau) / runningSum : 1;
  }

  // 3) 阈值首谷搜索（避免倍频/半频误判）
  let bestTau = -1;
  for (let tau = minLag; tau <= maxLag; tau++) {
    if (cmndf[tau] < threshold) {
      while (tau + 1 <= maxLag && cmndf[tau + 1] < cmndf[tau]) {
        tau++;
      }
      bestTau = tau;
      break;
    }
  }
  if (bestTau === -1) {
    let minVal = Infinity;
    for (let tau = minLag; tau <= maxLag; tau++) {
      if (cmndf[tau] < minVal) {
        minVal = cmndf[tau];
        bestTau = tau;
      }
    }
  }
  if (bestTau <= 0) return null;

  const confidence = Math.max(0, Math.min(1, 1 - cmndf[bestTau]));
  if (confidence < minConfidence) return null;

  // 4) 抛物线插值亚采样点细化周期
  let refinedTau = bestTau;
  if (bestTau > 0 && bestTau + 1 < cmndf.length) {
    const a = cmndf[bestTau - 1];
    const b = cmndf[bestTau];
    const c = cmndf[bestTau + 1];
    const denom = 2 * (a - 2 * b + c);
    if (Math.abs(denom) > 1e-12) {
      const delta = (a - c) / denom;
      if (Math.abs(delta) < 1) {
        refinedTau = bestTau + delta;
      }
    }
  }
  if (refinedTau <= 0) return null;

  const freqHz = sr / refinedTau;
  if (!Number.isFinite(freqHz) || freqHz < minFreq || freqHz > maxFreq) return null;

  const midiFloat = 69 + 12 * Math.log2(freqHz / 440);
  const midi = Math.round(midiFloat);
  const centsOff = Math.round((midiFloat - midi) * 1000) / 10;
  const noteName = NOTE_NAMES[((midi % 12) + 12) % 12] + (Math.floor(midi / 12) - 1);

  return {
    freqHz,
    midi,
    noteName,
    centsOff,
    confidence,
  };
}

// 估计音高（基频 Hz）：对 PCM 分帧做自相关基频估计，取中值基频。
// 无音高信号（打击乐/噪声/静音）或超范围时返回 null。纯 JS 兜底（AUBIO_READY=false）。
export function extractPitch(pcm, { sampleRate, opts = {} } = {}) {
  const { data, sampleRate: sr } = toMono(pcm, sampleRate);
  if (!sr || sr <= 0 || !data || data.length < 2) return null;
  const minFreq = opts.minFreq ?? 60;
  const maxFreq = opts.maxFreq ?? 1200;
  if (minFreq <= 0 || maxFreq <= minFreq) return null;
  const minLag = Math.max(2, Math.floor(sr / maxFreq));
  const maxLag = Math.min(Math.floor(data.length / 2), Math.ceil(sr / minFreq));
  if (maxLag <= minLag) return null;

  const frameLen = opts.frameLen ?? Math.min(data.length, Math.max(256, Math.floor(sr * 0.04))); // ~40ms
  const hop = opts.hop ?? frameLen; // 非重叠分帧
  const freqs = [];
  for (let start = 0; start + frameLen <= data.length; start += hop) {
    const f = framePitch(data.subarray(start, start + frameLen), minLag, maxLag, sr);
    if (f != null) freqs.push(f);
  }
  if (freqs.length === 0) return null;
  freqs.sort((a, b) => a - b);
  const median = freqs[Math.floor(freqs.length / 2)];
  if (median < minFreq || median > maxFreq) return null; // 超范围视为无有效音高
  return median;
}

// 纯 JS 兜底起音检测（与 aubio 路径返回结构一致）：能量包络 ODF + 峰值拾取 + 自相关 BPM。
// padded/envelope 由 extractFeatures 前置计算（envelope 在 pad=FRAME 的头部静音上计算，
// 故检测到的帧时刻需减去 FRAME/sampleRate 偏移还原到原始 PCM 时间轴）。
function jsFallback(padded, envelope, sampleRate, thresholdMultiplier, minIntervalMs, noiseFloorRMS) {
  const odf = computeODF(envelope);
  const rawOnsets = pickPeaks(odf, envelope, sampleRate, thresholdMultiplier, minIntervalMs, noiseFloorRMS);
  const offset = FRAME / sampleRate;
  const onsets = rawOnsets.map((t) => Math.max(0, t - offset));
  const bpm = estimateBPM(envelope, sampleRate);
  return { onsets, bpm };
}

export function extractFeatures(pcm, opts = {}) {
  const onsetParams = opts.onsetParams || {};
  const { data, sampleRate } = toMono(pcm, opts.sampleRate);
  if (!sampleRate || sampleRate <= 0) {
    throw new Error("extractFeatures: 未提供有效的 sampleRate");
  }
  const thresholdMultiplier =
    typeof onsetParams.thresholdMultiplier === "number" ? onsetParams.thresholdMultiplier : 1.0;
  const cymbalMode = onsetParams.cymbalMode === true;
  const minIntervalMs =
    typeof onsetParams.minIntervalMs === "number" ? onsetParams.minIntervalMs : DEFAULT_MIN_INTERVAL_MS;

  // 噪声底（可选）：传 number 视为 RMS 直接量，传 {rms} 取 rms；未传则无效（=0，不改变原阈值逻辑）
  const noiseFloor = opts.noiseFloor ?? null;
  const noiseFloorRMS =
    noiseFloor == null
      ? 0
      : typeof noiseFloor === "number"
        ? noiseFloor
        : (noiseFloor.rms ?? 0);
  // 频带滤波（可选）：当前仅支持高通；分析前对 data 副本做滤波，不修改原始入参。
  const filter = opts.filter ?? null;
  const useHighpass =
    filter && filter.type === "highpass" && sampleRate > 0 && (filter.cutoffHz ?? 80) > 0;

  // 军镲模式：对 PCM 做一阶高频预加重 y[n]=x[n]-CYMBAL_PREEMP*x[n-1]，
  // 缓解宽谱拖尾导致的漏检/误检。仅用于检测，响度统计仍用原始 data 反映真实力度。
  const proc = cymbalMode && data.length > 0 ? preEmphasis(data, CYMBAL_PREEMP) : data;

  // 滤波生效时：在 proc 副本上做高通（返回新数组，绝不原地修改）；
  // 但 onsetLoudness 仍用原始 data（见下方注释），以保留真实力度信息。
  const analyzeData = useHighpass ? highpass(proc, sampleRate, filter.cutoffHz ?? 80) : proc;

  // 前置 FRAME 长度静音：保证首个起音前存在整段低能量帧（frame 窗口=FRAME），避免首拍被 ODF 吸收
  const pad = FRAME;
  const padded = new Float32Array(analyzeData.length + pad);
  padded.set(analyzeData, pad);
  const envelope = computeEnvelope(padded);

  let onsets;
  let bpm;
  if (isAubioReady() && !opts.forceFallback) {
    // aubio 就位：onset 走 Onset（对 cymbal 预加重副本 proc 逐帧喂入，见下方注释）
    onsets = aubioOnsets(proc, sampleRate, { onsetMethod: onsetParams.onsetMethod, minIntervalMs });
    // 【Bug E 兜底】aubio 在极端环境下可能检出 0 个起音（如极弱信号 amp 过低），
    // 此时自动用纯 JS 兜底重算一次并采用其结果，避免用户完全检不到起音（返回值结构不变）。
    if (onsets.length === 0) {
      const fb = jsFallback(padded, envelope, sampleRate, thresholdMultiplier, minIntervalMs, noiseFloorRMS);
      onsets = fb.onsets;
      bpm = fb.bpm;
    } else {
      // bpm：优先 Tempo，≤0（短信号）回落纯 JS 自相关
      const ab = aubioBpm(proc, sampleRate);
      bpm = ab > 0 ? ab : estimateBPM(envelope, sampleRate);
    }
  } else {
    // 纯 JS 兜底（AUBIO_READY=false 或被 forceFallback 显式要求）：现有逻辑一行不删
    const fb = jsFallback(padded, envelope, sampleRate, thresholdMultiplier, minIntervalMs, noiseFloorRMS);
    onsets = fb.onsets;
    bpm = fb.bpm;
  }

  // 每个 onset 的响度：在原始 data 上 ±ONSET_LOUD_WIN 窗口取 RMS，
  // 再除以本段所有 onset RMS 的最大值 → 0–1（抗麦克风增益差异）。
  // 注意：此处必须用原始 data 而非经高通滤波的 analyzeData，否则会压低低频冲击的真实力度，
  // 导致力度维度评分失真；滤波只用于“检测”阶段，不影响“响度”统计。
  const onsetLoudness = computeOnsetLoudness(data, onsets, sampleRate);

  // 音高（基频 Hz）：纯 JS 自相关兜底；无音高信号（打击/噪声）时为 null。
  // 仅供 pitched 乐器评分使用；percussion 路径忽略该字段。
  const pitch = extractPitch(data, { sampleRate });

  return { onsets, bpm, envelope, onsetLoudness, pitch };
}

// 一阶高频预加重
function preEmphasis(data, coef) {
  const out = new Float32Array(data.length);
  if (data.length > 0) out[0] = data[0];
  for (let i = 1; i < data.length; i++) {
    out[i] = data[i] - coef * data[i - 1];
  }
  return out;
}

// 计算每个 onset 的相对响度（0–1）
function computeOnsetLoudness(data, onsets, sampleRate) {
  if (!onsets.length) return [];
  // 响度窗口：onset 检测通常落在能量上升起点（相对真实击打中心偏早，约 0~120ms），
  // 故向前取 50ms、向后取 250ms 以稳健覆盖击打主体能量；按本段最大 onset RMS 归一化到 0–1。
  const back = Math.max(1, Math.floor(0.05 * sampleRate)); // 向前 50ms
  const fwd = Math.max(1, Math.floor(0.25 * sampleRate));  // 向后 250ms
  const rmsList = onsets.map((t) => {
    const center = Math.round(t * sampleRate);
    const lo = Math.max(0, center - back);
    const hi = Math.min(data.length, center + fwd);
    let sum = 0;
    let n = 0;
    for (let i = lo; i < hi; i++) {
      const s = data[i] || 0;
      sum += s * s;
      n++;
    }
    return n > 0 ? Math.sqrt(sum / n) : 0;
  });
  // 以本段最大 onset RMS 为基准归一化
  let maxR = 0;
  for (const r of rmsList) if (r > maxR) maxR = r;
  const denom = maxR > 1e-9 ? maxR : 1e-9;
  return rmsList.map((r) => Math.min(1, r / denom));
}

export const AUBIO_READY = false;
