// src/main.js
// 乐训 v1 主编排（ES module，浏览器端，无打包步骤）
// 闭环：选乐器 → 开始节拍器 → 用户录音 → extractPCM → extractFeatures(带乐器参数) →
//        四维评分 → 雷达图 + 错误时间轴 → 存入 IndexedDB → 渲染结果区与历史列表（刷新后可回看）

import { parseTimeSignature, frequencyToCents } from "./theory/theory.js";
import { Metronome } from "./rhythm/metronome.js";
import { Recorder, extractPCM, pickRecordingMime } from "./recording/recorder.js";
import { extractFeatures, initAubio, isAubioReady } from "./analysis/features.js";
import { scoreRhythm, buildGrid, SCHEMA_VERSION } from "./scoring/rhythm.js";
import { putSession, getSessions, getSession, deleteSession } from "./pwa/db.js";
import { INSTRUMENT_PRESETS, getOnsetParams, getInstrument, loadInstruments } from "./instrument/instrument.js";
import { drawRadar } from "./ui/radar.js";
import { renderTimeline } from "./ui/timeline.js";

const RADAR_LABELS = { rhythm: "节奏", speed: "速度", completeness: "完整", dynamics: "力度", pitch: "音准" };

// 调试/控制台可见
window.LeTrain = {
  parseTimeSignature,
  Metronome,
  Recorder,
  extractPCM,
  pickRecordingMime,
  extractFeatures,
  scoreRhythm,
  buildGrid,
  SCHEMA_VERSION,
  getOnsetParams,
  drawRadar,
  renderTimeline,
  db: { putSession, getSessions, getSession, deleteSession },
};

// ---- DOM 引用 ----
const $ = (id) => document.getElementById(id);
const bpmEl = $("bpm");
const sigEl = $("timeSig");
const sigInfo = $("sigInfo");
const dot = $("beatDot");
const startBtn = $("startBtn");
const stopBtn = $("stopBtn");
const recBtn = $("recBtn");
const recState = $("recState");
const engineState = $("engineState");
const resultEl = $("result");
const historyEl = $("history");
const instrumentSel = $("instrument");
const radarEl = $("radar");
const timelineEl = $("timeline");
const calibBtn = $("calibBtn");
const calibState = $("calibState");

// ---- 状态 ----
let metro = null;
const recorder = new Recorder();
let recording = false;
let weightsCache = null; // 缓存 data/weights.json（按乐器类型的维度权重）
let noiseFloorState = null; // 环境校准结果 {rms, mean, std}；未校准为 null，跑分时不注入噪声门限

// 浏览器端：优先 fetch data/weights.json，失败回退默认（scoreRhythm 内部默认即打击乐 40/25/20/15）
async function fetchWeights(type = "percussion") {
  try {
    if (typeof fetch === "undefined") return null;
    const res = await fetch("data/weights.json");
    if (!res.ok) return null;
    const json = await res.json();
    const it = json.instrumentTypes?.[type] || json.instrumentTypes?.percussion;
    return it?.dimensions || null;
  } catch (e) {
    void e;
    return null;
  }
}

function refreshSig() {
  try {
    const s = parseTimeSignature(sigEl.value);
    sigInfo.textContent = `每小节 ${s.beatsPerBar} 拍`;
  } catch (e) {
    sigInfo.textContent = "拍号无效";
  }
}

// ---- 节拍器 ----
function startMetronome() {
  const bpm = Math.max(20, Math.min(300, Number(bpmEl.value) || 80));
  const sig = sigEl.value;
  metro = new Metronome({
    bpm,
    timeSignature: sig,
    onTick: ({ accent }) => {
      dot.classList.add("on");
      setTimeout(() => dot.classList.remove("on"), 80);
      void accent;
    },
  });
  stopBtn.disabled = false;
  startBtn.disabled = true;
  metro.start().catch((e) => {
    recState.textContent = "节拍器启动失败：" + e.message;
  });
}

function stopMetronome() {
  if (metro) metro.stop();
  dot.classList.remove("on");
  stopBtn.disabled = true;
  startBtn.disabled = false;
}

// ---- 评分闭环 ----
async function runPipeline(blob) {
  const bpm = Math.max(20, Math.min(300, Number(bpmEl.value) || 80));
  const timeSignature = sigEl.value;
  const sig = parseTimeSignature(timeSignature);
  const beatsPerBar = sig.beatsPerBar;
  const instrumentId = instrumentSel.value || "snare";

  resultEl.textContent = "分析中…";
  try {
    // 取该乐器的 onset 检测参数，注入特征提取
    const onsetParams = getOnsetParams(instrumentId);
    const pcm = await extractPCM(blob);
    // 若已做过环境校准：注入噪声底（noiseFloor）与高通滤波（filter），提升嘈杂环境鲁棒性；
    // 未校准时 extra 为空，行为完全等同于改动前。
    const extra = noiseFloorState
      ? { noiseFloor: noiseFloorState.rms, filter: { type: "highpass", cutoffHz: 80 } }
      : {};
    const features = extractFeatures(pcm, { sampleRate: pcm.sampleRate, onsetParams, ...extra });
    const duration = pcm.duration || pcm.length / pcm.sampleRate;
    const grid = buildGrid({ bpm, beatsPerBar, duration });

    // 按乐器类型分流：pitched（管乐）走音准四维，percussion（打击乐）走力度四维
    const inst = getInstrument(instrumentId);
    const instrumentType = inst.type === "pitched" ? "pitched" : "percussion";

    // 加载对应类型权重（失败回退默认）
    if (!weightsCache || weightsCache.__type !== instrumentType) {
      weightsCache = await fetchWeights(instrumentType);
      weightsCache = weightsCache ? { ...weightsCache, __type: instrumentType } : undefined;
    }

    // 管乐：由特征基频推算音分偏差，传入四维（含音准）评分；打击乐不传 pitch（恒 null）
    let pitch = null;
    if (instrumentType === "pitched" && Number.isFinite(features.pitch) && features.pitch > 0) {
      pitch = frequencyToCents(features.pitch);
    }

    const score = scoreRhythm({
      onsets: features.onsets,
      onsetLoudness: features.onsetLoudness,
      grid,
      bpm,
      beatsPerBar,
      duration,
      startTime: 0,
      instrumentType,
      pitch,
      weights: weightsCache || undefined,
    });

    // 雷达图（纯 SVG）
    drawRadar(radarEl, score.dimensions, { labels: RADAR_LABELS, max: 100 });
    // 错误时间轴（点击回放）
    renderTimeline(timelineEl, { errors: score.errors, duration, audioBlob: blob });

    const session = {
      exercise: `节拍训练 ${timeSignature} @${bpm}BPM`,
      score: { ...score, schemaVersion: SCHEMA_VERSION },
      audioBlob: blob,
      instrumentId,
      instrumentType,
      meta: {
        bpm,
        timeSignature,
        beatsPerBar,
        detectedBpm: features.bpm,
        duration,
        onsetCount: features.onsets.length,
        instrumentId,
        instrumentType,
      },
    };
    const id = await putSession(session);
    session.id = id;
    renderResult(session);
    // 【Bug D 修复】诊断信息：采样率/时长/起音数/引擎/峰值/RMS，便于真机问题定位。
    // 峰值与 RMS 直接由 pcm.channelData[0] 计算；两者均过低提示录音电平不足。
    const ch0 = pcm.channelData && pcm.channelData[0];
    let peak = 0;
    let rms = 0;
    if (ch0 && ch0.length) {
      let sumSq = 0;
      for (let i = 0; i < ch0.length; i++) {
        const v = ch0[i] || 0;
        const a = Math.abs(v);
        if (a > peak) peak = a;
        sumSq += v * v;
      }
      rms = Math.sqrt(sumSq / ch0.length);
    }
    const engineTag = isAubioReady() ? "aubio" : "兜底";
    const dur = pcm.duration || (ch0 ? ch0.length / pcm.sampleRate : 0);
    let diag = `采样率 ${pcm.sampleRate}Hz ｜ 时长 ${dur.toFixed(1)}s ｜ 检测到起音 ${features.onsets.length} 个 ｜ 引擎 ${engineTag} ｜ 峰值 ${peak.toFixed(3)} ｜ RMS ${rms.toFixed(3)}`;
    if (peak < 0.005 && rms < 0.005) {
      diag += "\n⚠ 录音电平过低，请靠近麦克风或调大音量";
    }
    const diagEl = document.createElement("div");
    diagEl.className = "diag";
    diagEl.textContent = diag;
    resultEl.appendChild(diagEl);
    await refreshHistory();
    recState.textContent = "已完成评分并存档";
    return session;
  } catch (e) {
    resultEl.textContent = "评分失败：" + e.message;
    recState.textContent = "评分失败：" + e.message;
    throw e;
  }
}

// ---- 渲染 ----
function fmtTime(ts) {
  const d = new Date(ts);
  return d.toLocaleString("zh-CN", { hour12: false });
}

function renderScoreInto(el, session) {
  const s = session.score || {};
  const d = s.dimensions || {};
  const meta = session.meta || {};
  const inst = meta.instrumentId ? getInstrument(meta.instrumentId) : null;
  const lines = [];
  lines.push(`练习：${session.exercise}`);
  if (inst) lines.push(`乐器：${inst.label}`);
  lines.push(`总分：${s.total ?? "—"}/100`);
  lines.push(
    `维度：节奏 ${d.rhythm ?? "—"} ｜ 速度稳定 ${d.speed ?? "—"} ｜ 完整性 ${d.completeness ?? "—"} ｜ 力度 ${d.dynamics ?? "—"} ｜ 音准 ${d.pitch ?? "—"}`
  );
  if (meta.detectedBpm) {
    lines.push(`检测 BPM：${meta.detectedBpm} ｜ 起音数：${meta.onsetCount ?? "—"}`);
  }
  if (s.comment) lines.push("\n评语：\n" + s.comment);
  if (s.plan) lines.push("\n训练计划：\n" + s.plan);
  el.textContent = lines.join("\n");
}

function renderResult(session) {
  renderScoreInto(resultEl, session);
  const old = resultEl.querySelector("audio");
  if (old) old.remove();
  if (session.audioBlob) {
    const a = document.createElement("audio");
    a.controls = true;
    a.src = URL.createObjectURL(session.audioBlob);
    resultEl.appendChild(a);
  }
}

// ---- 历史 ----
async function refreshHistory() {
  let list;
  try {
    list = await getSessions({ limit: 50 });
  } catch (e) {
    historyEl.innerHTML = `<li class="hint">历史加载失败：${e.message}</li>`;
    return;
  }
  if (!list.length) {
    historyEl.innerHTML = `<li class="hint">（暂无记录）</li>`;
    return;
  }
  historyEl.innerHTML = "";
  for (const item of list) {
    const li = document.createElement("li");
    const total = item.score?.total ?? "—";
    const created = fmtTime(item.createdAt);
    const instLabel = item.meta?.instrumentId
      ? (getInstrument(item.meta.instrumentId).label || "")
      : "";
    const main = document.createElement("div");
    main.className = "hist-main";
    main.innerHTML =
      `<span class="hist-ex">${item.exercise}</span> ` +
      `<span class="hist-score">${total}分</span>`;
    const sub = document.createElement("div");
    sub.className = "hint";
    sub.textContent =
      `${created}${instLabel ? " · " + instLabel : ""}${item.hasAudio ? " · 含录音" : ""}`;
    li.appendChild(main);
    li.appendChild(sub);
    li.addEventListener("click", () => viewSession(item.id));
    historyEl.appendChild(li);
  }
}

async function viewSession(id) {
  try {
    const session = await getSession(id);
    if (!session) {
      resultEl.textContent = "未找到该会话";
      return;
    }
    renderResult(session);
    // 回看时重渲染雷达图与时间轴（若有 errors 与录音）
    const d = session.score?.dimensions;
    if (d && radarEl) drawRadar(radarEl, d, { labels: RADAR_LABELS, max: 100 });
    if (session.score?.errors && timelineEl) {
      renderTimeline(timelineEl, {
        errors: session.score.errors,
        duration: session.meta?.duration || 0,
        audioBlob: session.audioBlob,
      });
    }
  } catch (e) {
    resultEl.textContent = "回看失败：" + e.message;
  }
}

// ---- 环境校准 ----
// 采集一小段环境底噪（复用已开或新建的麦克风流），估算噪声 RMS 供特征提取做噪声门限。
// 注意：校准复用同一 stream，绝不 close 流（后续正式录音要复用同一麦克风连接）。
async function calibrate() {
  try {
    if (!recorder.stream) await recorder.open();
    noiseFloorState = await recorder.captureSilence(1.0);
    const rms = noiseFloorState.rms;
    calibState.textContent = `已校准（底噪 RMS=${rms.toFixed(4)}）`;
  } catch (e) {
    calibState.textContent = "校准失败：" + e.message;
  }
}

// ---- 录音 ----
async function toggleRecord() {
  try {
    if (!recording) {
      if (!recorder.stream) await recorder.open();
      recording = true;
      recorder.start();
      recBtn.textContent = "停止录音";
      recState.textContent = "录音中… (" + (recorder.mimeType || "默认") + ")";
    } else {
      const blob = await recorder.stop();
      recording = false;
      recBtn.textContent = "录音";
      recState.textContent = `已录 ${(blob.size / 1024).toFixed(1)}KB，评分中…`;
      await runPipeline(blob);
      recorder.close();
    }
  } catch (e) {
    recState.textContent = "录音失败：" + e.message;
    recording = false;
    recBtn.textContent = "录音";
  }
}

// 填充乐器下拉
function fillInstruments() {
  if (!instrumentSel) return;
  instrumentSel.innerHTML = "";
  // v1 仅支持打击乐（设计要求 v0.2，音准属 M2）；管乐预设保留在配置中作为 M2 预留，暂不在 UI 暴露
  for (const p of INSTRUMENT_PRESETS) {
    if (p.type !== "percussion") continue;
    const opt = document.createElement("option");
    opt.value = p.id;
    opt.textContent = p.label;
    instrumentSel.appendChild(opt);
  }
}

// ---- 接线 ----
async function wireUI() {
  // 【Bug C 修复】主流程此前从未调用 initAubio()，导致浏览器端 aubio 永远不就位、始终走纯 JS 兜底。
  // 现于启动时预热 aubio，并把引擎状态写到录音面板的状态位（aubio 已就绪 / 纯 JS 兜底）。
  try {
    await initAubio();
  } catch (e) {
    void e;
  }
  if (engineState) {
    engineState.textContent = isAubioReady() ? "引擎：aubio 已就绪" : "引擎：纯 JS 兜底";
  }
  // 浏览器端优先加载远端乐器配置（失败回退内嵌默认）
  try {
    await loadInstruments();
    fillInstruments();
  } catch (e) {
    void e;
    fillInstruments();
  }
  sigEl.addEventListener("change", refreshSig);
  refreshSig();
  startBtn.addEventListener("click", startMetronome);
  stopBtn.addEventListener("click", stopMetronome);
  recBtn.addEventListener("click", toggleRecord);
  if (calibBtn) calibBtn.addEventListener("click", calibrate);
}

wireUI();
refreshHistory();
