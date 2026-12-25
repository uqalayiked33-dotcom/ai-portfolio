// src/instrument/instrument.js
// 乐训 v1 乐器预设模块（ES module，浏览器/Node 通用，零第三方依赖）
//
// v1 支持打击乐（大鼓/小军鼓/军镲）+ 管乐（M2 音准训练，type:'pitched'），按乐器族微调 onset 检测参数预设。
// 浏览器端优先 fetch data/instruments.json，读取失败（离线/Node/tests）回退内嵌默认，
// 保证端侧离线可用、单测无需网络。

// 打击乐内嵌预设（与 data/instruments.json 镜像，作为离线/测试回退）
const PERCUSSION_EMBEDDED = [
  {
    id: "bass_drum",
    label: "大鼓",
    type: "percussion",
    onsetParams: { thresholdMultiplier: 1.0, cymbalMode: false, minIntervalMs: 80 },
    dimensions: ["rhythm", "speed", "completeness", "dynamics"],
  },
  {
    id: "snare",
    label: "小军鼓",
    type: "percussion",
    onsetParams: { thresholdMultiplier: 1.0, cymbalMode: false, minIntervalMs: 60 },
    dimensions: ["rhythm", "speed", "completeness", "dynamics"],
  },
  {
    id: "cymbal",
    label: "军镲",
    type: "percussion",
    // 军镲：高频宽谱，开启 cymbalMode（高频预加重 + 放宽最小间隔），阈值倍率略低更灵敏
    onsetParams: { thresholdMultiplier: 0.9, cymbalMode: true, minIntervalMs: 150 },
    dimensions: ["rhythm", "speed", "completeness", "dynamics"],
  },
  {
    // 通用声源档：拍手（宽谱、高频突出，复用军镲类灵敏参数）
    id: "clap",
    label: "拍手",
    type: "percussion",
    onsetParams: { thresholdMultiplier: 0.9, cymbalMode: true, minIntervalMs: 80 },
    dimensions: ["rhythm", "speed", "completeness", "dynamics"],
  },
  {
    // 通用声源档：拍桌/拍腿（中低频冲击，保守灵敏参数）
    id: "table",
    label: "拍桌/拍腿",
    type: "percussion",
    onsetParams: { thresholdMultiplier: 1.0, cymbalMode: false, minIntervalMs: 80 },
    dimensions: ["rhythm", "speed", "completeness", "dynamics"],
  },
];

// 管乐预设（M2 音准训练启用，type:'pitched'）。
// 有固定音高（单声部），启用音准维度；onset 检测用保守默认参数，dimensions 含 pitch。
const PITCHED_PRESETS = [
  {
    id: "trumpet",
    label: "小号",
    type: "pitched",
    onsetParams: { thresholdMultiplier: 1.0, cymbalMode: false, minIntervalMs: 60 },
    dimensions: ["pitch", "rhythm", "speed", "completeness"],
  },
  {
    id: "trombone",
    label: "次中音长号",
    type: "pitched",
    onsetParams: { thresholdMultiplier: 1.0, cymbalMode: false, minIntervalMs: 60 },
    dimensions: ["pitch", "rhythm", "speed", "completeness"],
  },
  {
    id: "euphonium",
    label: "上低音号",
    type: "pitched",
    onsetParams: { thresholdMultiplier: 1.0, cymbalMode: false, minIntervalMs: 60 },
    dimensions: ["pitch", "rhythm", "speed", "completeness"],
  },
  {
    id: "saxophone",
    label: "萨克斯",
    type: "pitched",
    onsetParams: { thresholdMultiplier: 1.0, cymbalMode: false, minIntervalMs: 60 },
    dimensions: ["pitch", "rhythm", "speed", "completeness"],
  },
  {
    id: "clarinet",
    label: "黑管",
    type: "pitched",
    onsetParams: { thresholdMultiplier: 1.0, cymbalMode: false, minIntervalMs: 60 },
    dimensions: ["pitch", "rhythm", "speed", "completeness"],
  },
];

// 合并内嵌默认（打击乐 + 管乐），作为离线/测试回退
const EMBEDDED_PRESETS = [...PERCUSSION_EMBEDDED, ...PITCHED_PRESETS];

// 通用声源档（无需乐器）：拍手 / 拍桌，供 UI 单独归类与提示
export const UNIVERSAL_IDS = ["clap", "table"];

// 模块级可变引用：默认内嵌，loadInstruments() 成功后替换为远端配置
let PRESETS = EMBEDDED_PRESETS;

// 导出常量
export const INSTRUMENT_PRESETS = EMBEDDED_PRESETS;
export const INSTRUMENT_TYPE = "percussion";
export const PERCUSSION_DIMENSIONS = ["rhythm", "speed", "completeness", "dynamics"];

// 便捷判断：id 是否为打击乐
export function isPercussion(id) {
  const p = getInstrument(id);
  return p.type === "percussion";
}

// 取乐器预设；未知 id 回退到默认（小军鼓）
export function getInstrument(id) {
  const found = PRESETS.find((p) => p.id === id);
  return found || PRESETS[1]; // 默认小军鼓
}

// 取 onset 检测参数（深拷贝，避免外部篡改内部引用）
export function getOnsetParams(id) {
  const p = getInstrument(id);
  return {
    thresholdMultiplier: p.onsetParams.thresholdMultiplier,
    cymbalMode: p.onsetParams.cymbalMode,
    minIntervalMs: p.onsetParams.minIntervalMs,
  };
}

// 取该乐器启用的评分维度
export function getDimensions(id) {
  return [...getInstrument(id).dimensions];
}

// 浏览器端可选：优先读取 data/instruments.json，失败回退内嵌默认。
// 读取成功后更新模块级 PRESETS，使 getInstrument 等即时生效。返回当前生效的预设数组。
export async function loadInstruments() {
  try {
    if (typeof fetch === "undefined") return PRESETS;
    const url = new URL("../data/instruments.json", import.meta.url).href;
    const res = await fetch(url);
    if (!res.ok) throw new Error("instruments.json 状态 " + res.status);
    const json = await res.json();
    if (json && Array.isArray(json.presets) && json.presets.length) {
      PRESETS = json.presets;
    }
  } catch (e) {
    // 离线或读取失败：保持内嵌默认（保证端侧可用）
    void e;
  }
  return PRESETS;
}
