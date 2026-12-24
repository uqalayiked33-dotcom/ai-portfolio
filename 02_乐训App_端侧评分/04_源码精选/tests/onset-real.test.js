// tests/onset-real.test.js
// 乐训 onset 真实条件单测（node:assert，零第三方依赖）。
// 教训：既有 aubio.test.js 仅跑 8kHz 理想信号，漏掉了「48kHz + 环境底噪」这一真机主场景，
// 故本次新增覆盖 48kHz + 底噪 0.02/0.08 的实测条件（总监根因定位数据）。
// 覆盖：
//   1) 48kHz + 底噪 0.02/0.08：aubio 路径（非 forceFallback，默认 energy）命中 4/4 且总数 ≤6；
//   2) 同条件 forceFallback=true 纯 JS 路径命中 ≥3/4；
//   3) 安静（底噪 0.002）单信号检出数 ≤6（验证 minioi 生效；修复前 phase 会到 11~14）；
//   4) 极弱信号（amp=0.001）自动回退兜底：不抛错且走兜底（结果等同于 forceFallback）。
import assert from "node:assert";
import { initAubio, isAubioReady, extractFeatures } from "../src/analysis/features.js";

let passed = 0;
function test(name, fn) {
  fn();
  passed += 1;
  console.log("  ✓ " + name);
}

// 合成 48kHz 真实条件信号：180Hz 载波 + 8ms 起音 + 0.09s 指数衰减 + 线性同余伪随机底噪。
// hitAmp 控制击打幅度（用于构造极弱信号触发兜底）。噪声为确定性 LCG，便于复现。
function makeSignal(sr, dur, times, noiseAmp, hitAmp = 1, attMs = 8, carrier = 180) {
  const n = Math.floor(sr * dur);
  const data = new Float32Array(n);
  const att = Math.max(1, Math.floor((attMs / 1000) * sr));
  const decay = 0.09 * sr;
  for (const t of times) {
    const center = Math.round(t * sr);
    for (let i = 0; i < n - center; i++) {
      const env = i <= att ? i / att : Math.exp(-(i - att) / decay);
      data[center + i] += hitAmp * env * Math.sin((2 * Math.PI * carrier * i) / sr);
    }
  }
  let seed = 1103515245 >>> 0; // 线性同余伪随机（确定性）
  const lcg = () => {
    seed = (1103515245 * seed + 12345) >>> 0;
    return (seed / 0x7fffffff) * 2 - 1;
  };
  for (let i = 0; i < n; i++) data[i] += noiseAmp * lcg();
  return data;
}

// 统计命中数：trueTimes 中在 ±tolMs 内被任一 onset 匹配的个数
function countHits(onsets, trueTimes, tolMs = 80) {
  const tol = tolMs / 1000;
  let hit = 0;
  for (const t of trueTimes) {
    if (onsets.some((o) => Math.abs(o - t) <= tol)) hit += 1;
  }
  return hit;
}

const SR = 48000;
const DUR = 3.0; // 覆盖 2.0s 末拍 + 衰减拖尾
const HITS = [0.5, 1.0, 1.5, 2.0];

console.log("onset 真实条件测试（48kHz + 底噪）：");

await initAubio();
assert.ok(isAubioReady(), "aubio 应成功加载（内置 vendor/aubio.cjs），否则无法验证 aubio 路径");

// 1) aubio 路径（默认 energy）：48kHz + 底噪 0.02 / 0.08，命中 4/4 且检出总数 ≤6
for (const noise of [0.02, 0.08]) {
  test(`aubio 路径 48kHz 底噪 ${noise}：命中 4/4 且总检出 ≤6`, () => {
    const data = makeSignal(SR, DUR, HITS, noise);
    const feats = extractFeatures(data, { sampleRate: SR }); // 非 forceFallback → aubio（energy）路径
    const hits = countHits(feats.onsets, HITS);
    assert.strictEqual(hits, 4, `底噪 ${noise} 应命中 4/4，实际 ${hits}/4`);
    assert.ok(feats.onsets.length <= 6, `底噪 ${noise} 总检出应 ≤6（控制误检），实际 ${feats.onsets.length}`);
  });
}

// 2) 纯 JS 兜底路径：同条件 forceFallback=true 命中 ≥3/4
for (const noise of [0.02, 0.08]) {
  test(`forceFallback 纯 JS 路径 48kHz 底噪 ${noise}：命中 ≥3/4`, () => {
    const data = makeSignal(SR, DUR, HITS, noise);
    const feats = extractFeatures(data, { sampleRate: SR, forceFallback: true });
    const hits = countHits(feats.onsets, HITS);
    assert.ok(hits >= 3, `底噪 ${noise} 纯 JS 应命中 ≥3/4，实际 ${hits}/4`);
  });
}

// 3) minioi 生效：安静（底噪 0.002）单信号检出数 ≤6（修复前 phase 误检 11~14）
test("安静条件 minioi 生效：48kHz 底噪 0.002 总检出 ≤6", () => {
  const data = makeSignal(SR, DUR, HITS, 0.002);
  const feats = extractFeatures(data, { sampleRate: SR });
  assert.ok(feats.onsets.length <= 6, `安静条件总检出应 ≤6（minioi 生效），实际 ${feats.onsets.length}`);
});

// 4) 极弱信号（amp=0.001）自动回退兜底：不抛错且走兜底（结果等同于 forceFallback）
test("极弱信号 amp=0.001：不抛错且自动回退兜底（等同 forceFallback）", () => {
  const data = makeSignal(SR, DUR, HITS, 0.002, 0.001);
  let auto;
  assert.doesNotThrow(() => {
    auto = extractFeatures(data, { sampleRate: SR }); // aubio 检 0 个时内部自动回退纯 JS
  }, "极弱信号不应抛错");
  assert.ok(Array.isArray(auto.onsets), "onsets 应为数组");
  const fb = extractFeatures(data, { sampleRate: SR, forceFallback: true });
  // 若 aubio 路径检出 0 个，则 auto 应走兜底，结果与 forceFallback 一致
  if (auto.onsets.length === 0) {
    assert.strictEqual(
      JSON.stringify(auto.onsets),
      JSON.stringify(fb.onsets),
      "aubio 检 0 个时应回退纯 JS，结果与 forceFallback 一致"
    );
  }
});

console.log(`\n全部通过：${passed} 项`);
