// tests/pitch.test.js
// 乐训 detectPitch（YIN 简化法）与 pitched 音准评分聚合单测。
// 运行：node tests/pitch.test.js（退出码 0 为通过）
import assert from "node:assert";
import { detectPitch } from "../src/analysis/features.js";
import { scoreRhythm, buildGrid } from "../src/scoring/rhythm.js";

function synthSine(freqHz, sampleRate, durationSec, amplitude = 0.5) {
  const n = Math.floor(sampleRate * durationSec);
  const out = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    out[i] = amplitude * Math.sin((2 * Math.PI * freqHz * i) / sampleRate);
  }
  return out;
}

// 确定性 LCG 伪随机噪声（避免 Math.random 破坏测试可复现性）
function synthNoise(sampleRate, durationSec, amplitude = 0.2) {
  const n = Math.floor(sampleRate * durationSec);
  const out = new Float32Array(n);
  let seed = 123456789;
  for (let i = 0; i < n; i++) {
    seed = (1664525 * seed + 1013904223) >>> 0;
    const u = (seed / 0xffffffff) * 2 - 1;
    out[i] = u * amplitude;
  }
  return out;
}

let passed = 0;
function check(name, fn) {
  fn();
  passed++;
  console.log(`  ✓ ${name}`);
}

console.log("analysis/detectPitch 与音准评分测试：");

check("440Hz A4 正弦波（44.1kHz）→ noteName=A4, midi=69, 误差 < 3 cents", () => {
  const sr = 44100;
  const pcm = synthSine(440, sr, 0.2);
  const res = detectPitch(pcm, sr);
  assert.ok(res !== null, "应检出有效基频");
  assert.strictEqual(res.midi, 69, `midi 应为 69，实际 ${res.midi}`);
  assert.strictEqual(res.noteName, "A4", `noteName 应为 A4，实际 ${res.noteName}`);
  assert.ok(Math.abs(res.centsOff) < 3, `centsOff 误差应 < 3 cents，实际 ${res.centsOff}`);
  assert.ok(res.confidence > 0.9, `confidence 应 > 0.9，实际 ${res.confidence}`);
});

check("偏高 25 cents 正弦波（44.1kHz）→ centsOff ≈ +25, 误差 < 3 cents", () => {
  const sr = 44100;
  const targetFreq = 440 * Math.pow(2, 25 / 1200);
  const pcm = synthSine(targetFreq, sr, 0.2);
  const res = detectPitch(pcm, sr);
  assert.ok(res !== null, "应检出有效基频");
  assert.strictEqual(res.midi, 69, `midi 应为 69，实际 ${res.midi}`);
  assert.strictEqual(res.noteName, "A4", `noteName 应为 A4，实际 ${res.noteName}`);
  assert.ok(
    Math.abs(res.centsOff - 25) < 3,
    `centsOff 应接近 +25（误差 < 3 cents），实际 ${res.centsOff}`
  );
  assert.ok(res.confidence > 0.9, `confidence 应 > 0.9，实际 ${res.confidence}`);
});

check("48kHz 采样率下 440Hz A4 正弦波 → 误差 < 3 cents", () => {
  const sr = 48000;
  const pcm = synthSine(440, sr, 0.2);
  const res = detectPitch(pcm, sr);
  assert.ok(res !== null, "应检出有效基频");
  assert.strictEqual(res.noteName, "A4");
  assert.ok(Math.abs(res.centsOff) < 3, `48kHz 下误差应 < 3 cents，实际 ${res.centsOff}`);
});

check("静音帧 → 返回 null", () => {
  const sr = 44100;
  const silence = new Float32Array(Math.floor(sr * 0.1));
  assert.strictEqual(detectPitch(silence, sr), null, "全零静音应返回 null");
  const tiny = synthSine(440, sr, 0.1, 1e-4);
  assert.strictEqual(detectPitch(tiny, sr), null, "极微弱底噪应返回 null");
});

check("非周期白噪声（低置信度）→ 返回 null", () => {
  const sr = 44100;
  const noise = synthNoise(sr, 0.2, 0.2);
  assert.strictEqual(detectPitch(noise, sr), null, "白噪声应返回 null");
});

check("scoreRhythm pitched 模式：传入数值/detectPitch 对象均可正确聚合", () => {
  const grid = buildGrid({ bpm: 120, beatsPerBar: 4, duration: 4 });
  const onsets = grid.slice();

  const resNum = scoreRhythm({
    onsets,
    grid,
    instrumentType: "pitched",
    pitch: 80,
  });
  assert.strictEqual(resNum.dimensions.pitch, 80);
  assert.strictEqual(resNum.dimensions.dynamics, null);
  assert.ok(resNum.total >= 0 && resNum.total <= 100);

  const pitchObj = detectPitch(synthSine(440, 44100, 0.2), 44100);
  const resObj = scoreRhythm({
    onsets,
    grid,
    instrumentType: "pitched",
    pitch: pitchObj,
  });
  assert.ok(resObj.dimensions.pitch >= 95, `A4 准确音高得分应接近满分，实际 ${resObj.dimensions.pitch}`);
  assert.strictEqual(resObj.dimensions.dynamics, null);
});

check("scoreRhythm pitched 模式：无有效单音时优雅降级按三维度归一化", () => {
  const grid = buildGrid({ bpm: 120, beatsPerBar: 4, duration: 4 });
  const onsets = grid.slice();
  const res = scoreRhythm({
    onsets,
    grid,
    instrumentType: "pitched",
    pitch: null,
  });
  assert.strictEqual(res.dimensions.pitch, null);
  assert.strictEqual(res.dimensions.dynamics, null);
  assert.ok(Number.isFinite(res.total) && res.total >= 95, `降级归一化后满分跟拍应接近 100，实际 ${res.total}`);
  assert.ok(typeof res.plan === "string" && res.plan.length > 0, "plan 应正常生成不崩溃");
});

console.log(`\n全部 ${passed} 项 pitch 断言通过 ✓`);
