// tests/aubio.test.js
// 乐训 M3 aubio 内置集成单测（node:assert，零第三方依赖）
// 验证：initAubio 预热后 isAubioReady 为真；aubio Onset 检测 3 个鼓点且时间对齐；
//       440Hz 正弦 pitch 路径落在 [430,450]；forceFallback 回落纯 JS 同形状；结果确定性可复现。
import assert from "node:assert";
import { initAubio, isAubioReady, extractFeatures, extractPitch } from "../src/analysis/features.js";

let passed = 0;
function test(name, fn) {
  fn();
  passed += 1;
  console.log("  ✓ " + name);
}

// 合成 3 个快起音鼓点（180Hz 载波，8ms 起音 + 指数衰减）
// env = i<=att ? i/att : exp(-(i-att)/(0.08*sr))
function makeHits(sr, dur, times, attMs = 8) {
  const n = Math.floor(sr * dur);
  const data = new Float32Array(n);
  const att = Math.max(1, Math.floor((attMs / 1000) * sr));
  const decay = 0.08 * sr;
  for (const t of times) {
    const center = Math.round(t * sr);
    for (let i = 0; i < n - center; i++) {
      const env = i <= att ? i / att : Math.exp(-(i - att) / decay);
      data[center + i] = env * Math.sin((2 * Math.PI * 180 * i) / sr);
    }
  }
  return data;
}

// 合成纯正弦（用于音高估计验证）
function makeSine(sr, dur, freq, amp = 0.5) {
  const n = Math.floor(sr * dur);
  const data = new Float32Array(n);
  for (let i = 0; i < n; i++) data[i] = amp * Math.sin((2 * Math.PI * freq * i) / sr);
  return data;
}

console.log("aubio 集成测试：");

// 必须先预热
await initAubio();

test("initAubio 后 isAubioReady() 为真", () => {
  assert.ok(isAubioReady(), "aubio 应成功加载（内置 vendor/aubio.cjs）");
});

test("extractFeatures 检测 3 个鼓点且每点与真实时刻差 ≤80ms（默认 energy 方法）", () => {
  // 注意：默认 onset 方法自 Bug A 修复后改为 'energy'（phase 在 48kHz+底噪下命中 0/4）。
  // energy 在 8kHz 理想信号首拍有约 56ms 系统性偏移，其余 ≤27ms；真机验收口径为 ±80ms
  // （见 onset-real.test.js 与总监实测），故此处容差取 80ms。
  const sr = 8000;
  const data = makeHits(sr, 2, [0.5, 1.0, 1.5]);
  const feats = extractFeatures(data, { sampleRate: sr });
  const trueTimes = [0.5, 1.0, 1.5];
  assert.strictEqual(feats.onsets.length, 3, `应检测到 3 个起音，实际 ${feats.onsets.length}`);
  for (let k = 0; k < 3; k++) {
    const diff = Math.abs(feats.onsets[k] - trueTimes[k]) * 1000;
    assert.ok(diff <= 80, `第 ${k + 1} 个 onset 与真实时刻差 ${diff.toFixed(1)}ms，应 ≤80ms`);
  }
});

test("440Hz 正弦的 pitch 路径落在 [430,450]", () => {
  const sr = 16000;
  const data = makeSine(sr, 1.0, 440);
  const feats = extractFeatures(data, { sampleRate: sr });
  assert.ok(feats.pitch != null, "pitch 不应为 null");
  assert.ok(feats.pitch >= 430 && feats.pitch <= 450, `pitch 应在 [430,450]，实际 ${feats.pitch}`);
});

test("forceFallback=true 回落纯 JS 不崩溃且返回同形状结果", () => {
  const sr = 8000;
  const data = makeHits(sr, 2, [0.5, 1.0, 1.5]);
  const feats = extractFeatures(data, { sampleRate: sr, forceFallback: true });
  assert.ok(Array.isArray(feats.onsets), "onsets 为数组");
  assert.ok(Array.isArray(feats.envelope), "envelope 为数组");
  assert.ok(Array.isArray(feats.onsetLoudness), "onsetLoudness 为数组");
  assert.strictEqual(feats.onsetLoudness.length, feats.onsets.length, "onsetLoudness 长度与 onsets 一致");
  assert.ok(typeof feats.bpm === "number", "bpm 为数值");
  // 纯 JS 兜底也应检出约 3 个起音（容差 ±1，因纯 JS 可能与 aubio 略有差异）
  assert.ok(Math.abs(feats.onsets.length - 3) <= 1, `纯 JS 兜底应检出约 3 个起音，实际 ${feats.onsets.length}`);
});

test("确定性：相同输入两次 extractFeatures 的 onsets JSON 相等", () => {
  const sr = 8000;
  const data = makeHits(sr, 2, [0.5, 1.0, 1.5]);
  const a = JSON.stringify(extractFeatures(data, { sampleRate: sr }).onsets);
  const b = JSON.stringify(extractFeatures(data, { sampleRate: sr }).onsets);
  assert.strictEqual(a, b, "相同输入应得到相同 onsets");
});

console.log(`\n全部通过：${passed} 项`);
