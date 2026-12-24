// tests/features.test.js
// 乐训 audio-analysis 特征提取单测（node:assert，无第三方框架）
// 验证 v1 新增：extractFeatures 返回 onsetLoudness（长度/范围），onsetParams 生效，确定性可复现。
import assert from "node:assert";
import { extractFeatures, extractPitch } from "../src/analysis/features.js";

let passed = 0;
function test(name, fn) {
  fn();
  passed += 1;
  console.log("  ✓ " + name);
}

// 构造合成 PCM：在指定时刻放置汉宁窗包络的正弦脉冲（模拟击打起音）
function makePcm(sr, dur, hits) {
  const n = Math.floor(sr * dur);
  const data = new Float32Array(n);
  const bumpLen = Math.floor(sr * 0.02); // 20ms 包络
  for (const [t, amp] of hits) {
    const center = Math.round(t * sr);
    for (let i = -bumpLen; i <= bumpLen; i++) {
      const idx = center + i;
      if (idx < 0 || idx >= n) continue;
      const w = 0.5 * (1 + Math.cos((Math.PI * i) / bumpLen));
      data[idx] = amp * w * Math.sin((2 * Math.PI * 200 * i) / sr);
    }
  }
  return data;
}

console.log("features 提取测试：");

test("返回 onsetLoudness 且长度与 onsets 一致、范围∈[0,1]", () => {
  const sr = 8000;
  const data = makePcm(sr, 2, [
    [0.5, 0.6],
    [1.0, 1.0],
    [1.5, 0.3],
  ]);
  const feats = extractFeatures(data, { sampleRate: sr });
  assert.ok(Array.isArray(feats.onsets), "onsets 为数组");
  assert.ok(Array.isArray(feats.onsetLoudness), "onsetLoudness 为数组");
  assert.strictEqual(feats.onsetLoudness.length, feats.onsets.length, "长度与 onsets 一致");
  for (const v of feats.onsetLoudness) {
    assert.ok(Number.isFinite(v), "onsetLoudness 为有限数");
    assert.ok(v >= 0 && v <= 1, `onsetLoudness∈[0,1]，实际 ${v}`);
  }
  // 最大相对响度应≈1（按本段最大 onset RMS 归一化）
  const maxL = Math.max(...feats.onsetLoudness);
  assert.ok(Math.abs(maxL - 1) < 1e-3, `最大响度应≈1，实际 ${maxL}`);
});

test("确定性：相同输入两次结果一致", () => {
  const sr = 8000;
  const data = makePcm(sr, 2, [
    [0.5, 0.6],
    [1.0, 1.0],
    [1.5, 0.3],
  ]);
  const a = JSON.stringify(extractFeatures(data, { sampleRate: sr }));
  const b = JSON.stringify(extractFeatures(data, { sampleRate: sr }));
  assert.strictEqual(a, b, "相同输入应得到相同输出");
});

test("onsetParams.cymbalMode 不崩溃且返回同形状", () => {
  const sr = 8000;
  const data = makePcm(sr, 2, [
    [0.5, 0.6],
    [1.0, 1.0],
    [1.5, 0.3],
  ]);
  const feats = extractFeatures(data, {
    sampleRate: sr,
    onsetParams: { thresholdMultiplier: 0.9, cymbalMode: true, minIntervalMs: 150 },
  });
  assert.ok(Array.isArray(feats.onsetLoudness));
  assert.strictEqual(feats.onsetLoudness.length, feats.onsets.length);
  for (const v of feats.onsetLoudness) {
    assert.ok(Number.isFinite(v) && v >= 0 && v <= 1, "归一化范围内");
  }
});

test("无 onsetParams 时仍返回 onsetLoudness", () => {
  const sr = 8000;
  const data = makePcm(sr, 2, [[0.5, 0.5], [1.0, 0.5]]);
  const feats = extractFeatures(data, { sampleRate: sr });
  assert.ok(Array.isArray(feats.onsetLoudness));
  assert.strictEqual(feats.onsetLoudness.length, feats.onsets.length);
});

// 构造一段纯正弦（用于音高估计验证）
function makeSine(sr, dur, freq, amp = 0.5) {
  const n = Math.floor(sr * dur);
  const data = new Float32Array(n);
  for (let i = 0; i < n; i++) data[i] = amp * Math.sin((2 * Math.PI * freq * i) / sr);
  return data;
}

test("extractPitch 对合成正弦(440Hz)返回接近基频(±10Hz)", () => {
  const sr = 16000;
  const data = makeSine(sr, 1.0, 440);
  const f = extractPitch(data, { sampleRate: sr });
  assert.ok(f != null, "应估计出基频而非 null");
  assert.ok(Math.abs(f - 440) <= 10, `基频应接近 440，实际 ${f}`);
});

test("extractFeatures 对纯正弦返回 pitch 为有限数", () => {
  const sr = 16000;
  const data = makeSine(sr, 1.0, 330);
  const feats = extractFeatures(data, { sampleRate: sr });
  assert.ok(feats.pitch != null, "pitch 不应为 null");
  assert.ok(Number.isFinite(feats.pitch), "pitch 为有限数");
  assert.ok(Math.abs(feats.pitch - 330) <= 15, `pitch 应接近 330，实际 ${feats.pitch}`);
});

test("extractFeatures 对静音/噪声返回 pitch 为 null", () => {
  const sr = 16000;
  const data = new Float32Array(Math.floor(sr * 0.5)); // 全零
  const feats = extractFeatures(data, { sampleRate: sr });
  assert.strictEqual(feats.pitch, null, "无音高信号 pitch 应为 null");
});

console.log(`\n全部通过：${passed} 项`);
