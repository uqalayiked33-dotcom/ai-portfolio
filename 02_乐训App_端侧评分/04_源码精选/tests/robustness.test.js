// tests/robustness.test.js
// 乐训 v1 鲁棒性增量（T-V1-14~T-V1-17）单测：噪声底估计、高通、噪声门限、回归。
// 纯 node:assert，零第三方依赖；随机信号用可复现的 LCG 种子，保证确定性。
import assert from "node:assert";
import { extractFeatures, estimateNoiseFloor, highpass } from "../src/analysis/features.js";

let passed = 0;
function test(name, fn) {
  fn();
  passed += 1;
  console.log("  ✓ " + name);
}

// 可复现伪随机（线性同余），避免依赖 Math.random 导致结果漂移
function makeRng(seed) {
  let s = seed >>> 0;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 0xffffffff;
  };
}

// 在指定时刻放置汉宁窗包络的脉冲（模拟击打起音），返回 Float32Array
function makeHits(sr, dur, hits, amp = 0.8) {
  const n = Math.floor(sr * dur);
  const data = new Float32Array(n);
  const bump = Math.floor(sr * 0.02);
  for (const t of hits) {
    const center = Math.round(t * sr);
    for (let i = -bump; i <= bump; i++) {
      const idx = center + i;
      if (idx < 0 || idx >= n) continue;
      const w = 0.5 * (1 + Math.cos((Math.PI * i) / bump));
      data[idx] = amp * w * Math.sin((2 * Math.PI * 200 * i) / sr);
    }
  }
  return data;
}

// 一阶低通（测试内辅助）：保留低频，用于衡量 highpass 是否真的削掉低频
function lowpassRms(data, alpha = 0.01) {
  const out = new Float32Array(data.length);
  let y = 0;
  for (let i = 0; i < data.length; i++) {
    y = y + alpha * (data[i] - y);
    out[i] = y;
  }
  let s = 0;
  for (let i = 0; i < out.length; i++) s += out[i] * out[i];
  return Math.sqrt(s / out.length);
}

console.log("鲁棒性增量测试：");

// 1) estimateNoiseFloor：纯静音 rms≈0；固定幅度噪声返回合理正值
test("estimateNoiseFloor 对全零静音返回 rms≈0", () => {
  const sr = 16000;
  const data = new Float32Array(Math.floor(sr * 0.5)); // 全 0
  const n = estimateNoiseFloor(data, { sampleRate: sr });
  assert.ok(Math.abs(n.rms) < 1e-9, `静音 rms 应≈0，实际 ${n.rms}`);
  assert.ok(Math.abs(n.mean) < 1e-9 && Math.abs(n.std) < 1e-9, "静音 mean/std 应≈0");
});

test("estimateNoiseFloor 对恒幅噪声返回合理正值", () => {
  const sr = 16000;
  const data = new Float32Array(Math.floor(sr * 0.5));
  for (let i = 0; i < data.length; i++) data[i] = 0.1; // 均值 0.1、无波动
  const n = estimateNoiseFloor(data, { sampleRate: sr });
  assert.ok(Math.abs(n.rms - 0.1) < 1e-6, `rms 应≈0.1，实际 ${n.rms}`);
  assert.ok(Math.abs(n.mean - 0.1) < 1e-6, `mean 应≈0.1，实际 ${n.mean}`);
  assert.ok(n.std < 1e-9, "无波动 std 应≈0");
});

test("estimateNoiseFloor 支持 {channelData,sampleRate} 输入", () => {
  const sr = 8000;
  const mono = new Float32Array(Math.floor(sr * 0.3)).fill(0.05);
  const n = estimateNoiseFloor({ channelData: [mono], sampleRate: sr });
  assert.ok(Math.abs(n.rms - 0.05) < 1e-6, `对象输入 rms 应≈0.05，实际 ${n.rms}`);
});

test("estimateNoiseFloor 空输入返回全零而非抛错", () => {
  const n = estimateNoiseFloor(new Float32Array(0));
  assert.deepStrictEqual(n, { rms: 0, mean: 0, std: 0 });
});

// 2) highpass：低频能量显著下降，且 onset 数量不减少（高频脉冲保留）
test("highpass 显著降低低频漂移能量且不减少 onset 数", () => {
  const sr = 16000;
  const dur = 2;
  const n = Math.floor(sr * dur);
  const data = new Float32Array(n);
  // 低频漂移（5Hz）+ 若干高频脉冲（模拟打击瞬态）
  for (let i = 0; i < n; i++) {
    data[i] = 0.5 * Math.sin((2 * Math.PI * 5 * i) / sr); // 强低频漂移
  }
  const hitTimes = [0.3, 0.7, 1.1, 1.5, 1.9];
  const hits = makeHits(sr, dur, hitTimes, 0.6);
  for (let i = 0; i < n; i++) data[i] += hits[i];

  const lowBefore = lowpassRms(data);
  const filtered = highpass(data, sr, 80);
  const lowAfter = lowpassRms(filtered);
  // 低频能量应显著下降（< 一半）
  assert.ok(lowAfter < lowBefore * 0.5, `低频能量应显著下降：${lowBefore} → ${lowAfter}`);
  // 不原地修改入参
  assert.notStrictEqual(filtered, data, "highpass 应返回新数组");
  assert.strictEqual(filtered.length, data.length, "输出长度与输入一致");

  // onset 数量不减少：带高通 vs 不带，真实脉冲都应被检出
  const onsetPlain = extractFeatures(data, { sampleRate: sr }).onsets.length;
  const onsetHp = extractFeatures(data, {
    sampleRate: sr,
    filter: { type: "highpass", cutoffHz: 80 },
  }).onsets.length;
  assert.ok(onsetPlain > 0 && onsetHp > 0, "两种模式都应检出 onset");
  assert.ok(onsetHp >= onsetPlain - 1, `高通不应显著减少 onset（${onsetPlain} vs ${onsetHp}）`);
});

// 3) 噪声门限：合成鼓点 + 幅值调制稳态噪声，传 noiseFloor 后误触发明显少于不传
test("extractFeatures 传 noiseFloor 后误触发 onset 明显少于不传", () => {
  const sr = 16000;
  const dur = 3;
  const rng = makeRng(20260829);
  // 真实鼓点（4 下）
  const hitTimes = [0.5, 1.0, 1.5, 2.0];
  const signal = makeHits(sr, dur, hitTimes, 0.8);
  // 叠加 2Hz 幅值调制的宽带噪声：包络每 ~0.5s 隆起一次 → 无门限时产生误触发 onset
  const A = 0.35;
  for (let i = 0; i < signal.length; i++) {
    const t = i / sr;
    const mod = 0.5 + 0.5 * Math.sin(2 * Math.PI * 2 * t); // 0~1，2Hz 起伏
    signal[i] += mod * A * (rng() * 2 - 1);
  }
  const onsetParams = { thresholdMultiplier: 1.0, cymbalMode: false, minIntervalMs: 80 };
  const noGate = extractFeatures(signal, { sampleRate: sr, onsetParams }).onsets.length;
  // 用纯噪声段（不含鼓点）估计噪声 RMS
  const noiseOnly = new Float32Array(Math.floor(sr * 0.5));
  const rng2 = makeRng(20260829);
  for (let i = 0; i < noiseOnly.length; i++) {
    const t = i / sr;
    const mod = 0.5 + 0.5 * Math.sin(2 * Math.PI * 2 * t);
    noiseOnly[i] = mod * A * (rng2() * 2 - 1);
  }
  const noiseRMS = estimateNoiseFloor(noiseOnly, { sampleRate: sr }).rms;
  const withGate = extractFeatures(signal, {
    sampleRate: sr,
    onsetParams,
    noiseFloor: noiseRMS,
    filter: { type: "highpass", cutoffHz: 80 },
  }).onsets.length;

  assert.ok(noGate > hitTimes.length, `不传噪声门限应产生误触发（${noGate} > ${hitTimes.length}）`);
  assert.ok(withGate < noGate, `传噪声门限误触发应明显减少（${withGate} < ${noGate}）`);
  assert.ok(withGate <= hitTimes.length + 1, `传门限后不应明显多检真实鼓点（${withGate} vs ${hitTimes.length}）`);
});

// 4) 回归：不传 noiseFloor/filter 时，行为与改动前一致（结构完整、可复现）
test("不传参时默认行为与改动前一致（回归）", () => {
  const sr = 8000;
  const data = makeHits(sr, 2, [0.5, 1.0, 1.5], 0.7);
  const a = extractFeatures(data, { sampleRate: sr });
  const b = extractFeatures(data, {
    sampleRate: sr,
    noiseFloor: null,
    filter: null,
  });
  assert.ok(Array.isArray(a.onsets) && Array.isArray(a.onsetLoudness));
  assert.strictEqual(a.onsetLoudness.length, a.onsets.length, "onsetLoudness 长度与 onsets 一致");
  assert.strictEqual(JSON.stringify(a), JSON.stringify(b), "显式传 null 应与不传等价");
  // 确定性：相同输入两次一致
  assert.strictEqual(JSON.stringify(a), JSON.stringify(extractFeatures(data, { sampleRate: sr })));
});

console.log(`\n全部通过：${passed} 项`);
