// tests/scoring.test.js
// 乐训 rhythm 评分确定性单测。运行：node tests/scoring.test.js（退出码 0 为通过）
import assert from "node:assert";
import { scoreRhythm, buildGrid, loadWeights, dynamicsScore, buildErrors } from "../src/scoring/rhythm.js";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const __dirname = dirname(fileURLToPath(import.meta.url));
const WEIGHTS_PATH = join(__dirname, "..", "data", "weights.json");

function approxGrid(bpm, beatsPerBar, duration, jitterMs = 0) {
  const grid = buildGrid({ bpm, beatsPerBar, duration });
  // 确定性抖动（正弦），模拟真实演奏且可复现
  return grid.map((t, i) => t + (jitterMs ? Math.sin(i * 1.3) * (jitterMs / 1000) : 0));
}

let passed = 0;
function check(name, fn) {
  fn();
  passed++;
  console.log(`  ✓ ${name}`);
}

// 验证 JSON 结构与可序列化性
function assertSchema(result) {
  assert.ok(result && typeof result === "object", "结果应为对象");
  assert.ok(result.dimensions && typeof result.dimensions === "object", "含 dimensions");
  for (const k of ["rhythm", "speed", "completeness"]) {
    assert.ok(Number.isFinite(result.dimensions[k]), `dimensions.${k} 为数值`);
  }
  assert.strictEqual(result.dimensions.pitch, null, "pitch 维度留 null");
  assert.ok(Number.isFinite(result.total), "total 为数值");
  assert.ok(typeof result.comment === "string" && result.comment.length > 0, "comment 为字符串");
  assert.ok(typeof result.plan === "string" && result.plan.length > 0, "plan 为字符串");
  // 可序列化（无循环、无函数）
  const json = JSON.stringify(result);
  assert.ok(json.length > 0);
  const reparsed = JSON.parse(json);
  assert.strictEqual(reparsed.dimensions.pitch, null);
  return json;
}

const main = async () => {
  const weights = await loadWeights(WEIGHTS_PATH);

  console.log("scoring/rhythm 测试：");

  check("合成完美跟拍 → 节奏满分、分数∈[0,100]", () => {
    const onsets = approxGrid(100, 4, 8, 0);
    const res = scoreRhythm({ onsets, bpm: 100, beatsPerBar: 4, duration: 8, weights });
    const json = assertSchema(res);
    assert.ok(res.dimensions.rhythm >= 95, `节奏应接近满分，实际 ${res.dimensions.rhythm}`);
    assert.ok(res.total >= 0 && res.total <= 100, "总分∈[0,100]");
  });

  check("抖动 ±20ms（容差内） → 仍高分", () => {
    const onsets = approxGrid(100, 4, 8, 20);
    const res = scoreRhythm({ onsets, bpm: 100, beatsPerBar: 4, duration: 8, weights });
    assertSchema(res);
    assert.ok(res.dimensions.rhythm > 60, `节奏应 >60，实际 ${res.dimensions.rhythm}`);
    assert.ok(res.total >= 0 && res.total <= 100);
  });

  check("严重拖拍（±150ms） → 节奏低分但仍∈[0,100]", () => {
    const onsets = approxGrid(100, 4, 8, 150);
    const res = scoreRhythm({ onsets, bpm: 100, beatsPerBar: 4, duration: 8, weights });
    assertSchema(res);
    assert.ok(res.dimensions.rhythm < 60, `节奏应明显偏低，实际 ${res.dimensions.rhythm}`);
    assert.ok(res.dimensions.rhythm >= 0 && res.dimensions.rhythm <= 100);
    assert.ok(res.total >= 0 && res.total <= 100);
  });

  check("完整性：仅命中一半网格 → completeness≈50", () => {
    const grid = buildGrid({ bpm: 100, beatsPerBar: 4, duration: 8 });
    const onsets = grid.filter((_, i) => i % 2 === 0); // 命中一半
    const res = scoreRhythm({ onsets, bpm: 100, beatsPerBar: 4, duration: 8, weights });
    assertSchema(res);
    assert.ok(Math.abs(res.dimensions.completeness - 50) <= 5, `完整性应≈50，实际 ${res.dimensions.completeness}`);
  });

  check("速度稳定性：等间隔 onset → speed 满分", () => {
    // 120 BPM 的稳定节拍，附 0.5% 抖动
    const onsets = [];
    let t = 0;
    for (let i = 0; i < 32; i++) {
      onsets.push(t + (i % 2 ? 1 : -1) * 0.0005);
      t += 60 / 120;
    }
    const res = scoreRhythm({ onsets, bpm: 120, beatsPerBar: 4, duration: t, weights });
    assertSchema(res);
    assert.ok(res.dimensions.speed >= 95, `speed 应接近满分，实际 ${res.dimensions.speed}`);
  });

  check("空 onset → 各维度为 0、不崩溃、total∈[0,100]", () => {
    const res = scoreRhythm({ onsets: [], bpm: 100, beatsPerBar: 4, duration: 8, weights });
    assertSchema(res);
    assert.strictEqual(res.dimensions.rhythm, 0);
    assert.strictEqual(res.dimensions.completeness, 0);
    assert.ok(res.total >= 0 && res.total <= 100);
  });

  check("显式 grid 与 pitch=null 稳定性", () => {
    const grid = [0, 0.5, 1.0, 1.5];
    const onsets = [0.01, 0.52, 1.03, 1.49];
    const res = scoreRhythm({ onsets, grid, weights });
    assertSchema(res);
    assert.strictEqual(res.dimensions.pitch, null);
    assert.ok(res.total >= 0 && res.total <= 100);
  });

  check("多次运行结果可复现（确定性）", () => {
    const onsets = approxGrid(90, 3, 6, 30);
    const a = JSON.stringify(scoreRhythm({ onsets, bpm: 90, beatsPerBar: 3, duration: 6, weights }));
    const b = JSON.stringify(scoreRhythm({ onsets, bpm: 90, beatsPerBar: 3, duration: 6, weights }));
    assert.strictEqual(a, b, "相同输入应得到相同输出");
  });

  // ---- v1 扩展断言（保留既有 pitch===null 与 rhythm/speed/completeness 有限数不破坏） ----

  check("力度维度存在且为有限数；errors 为数组", () => {
    const onsets = approxGrid(100, 4, 8, 10);
    const res = scoreRhythm({ onsets, bpm: 100, beatsPerBar: 4, duration: 8, weights });
    assertSchema(res);
    assert.ok(Number.isFinite(res.dimensions.dynamics), "dynamics 为有限数");
    assert.ok(Array.isArray(res.errors), "errors 为数组");
    assert.ok(res.errors.length > 0, "errors 非空（含 timing/miss）");
  });

  check("errors 字段齐备（time/type/magnitudeMs/direction 合法）", () => {
    const grid = [0, 0.5, 1.0, 1.5];
    const onsets = [0.01, 0.52, 1.03, 1.49];
    const res = scoreRhythm({ onsets, grid, weights });
    for (const e of res.errors) {
      assert.ok(typeof e.time === "number" && e.time >= 0, "time 为非负秒");
      assert.ok(["timing", "miss", "extra", "dynamics"].includes(e.type), "type 合法");
      assert.ok(
        ["early", "late", "louder", "softer", "none"].includes(e.direction),
        "direction 合法"
      );
      assert.ok(e.magnitudeMs === null || typeof e.magnitudeMs === "number", "magnitudeMs 为 number|null");
    }
  });

  check("力度维度纳入聚合：均匀 onsetLoudness → dynamics≈100，total≈加权和", () => {
    const onsets = approxGrid(100, 4, 8, 0);
    const onsetLoudness = onsets.map(() => 1); // 完全一致 → 力度满分
    const res = scoreRhythm({ onsets, onsetLoudness, bpm: 100, beatsPerBar: 4, duration: 8, weights });
    const expected = 100 * 0.4 + 100 * 0.25 + 100 * 0.2 + 100 * 0.15;
    assert.ok(Math.abs(res.total - expected) < 3, `total 应≈${expected}，实际 ${res.total}`);
    assert.ok(Math.abs(res.dimensions.dynamics - 100) < 3, "dynamics 应≈100");
  });

  check("dynamicsScore / buildErrors 可独立调用且确定性", () => {
    const a = dynamicsScore([1, 1, 1, 0.9], { consistency_k: 1.5 });
    const b = dynamicsScore([1, 1, 1, 0.9], { consistency_k: 1.5 });
    assert.strictEqual(a, b, "dynamicsScore 确定性");
    assert.ok(Number.isFinite(a), "dynamicsScore 有限");
    const errs = buildErrors({
      grid: [0, 0.5],
      onsets: [0.0, 0.55],
      onsetLoudness: [1, 1],
      toleranceMs: 40,
    });
    assert.ok(Array.isArray(errs) && errs.length > 0, "buildErrors 产出非空");
  });

  check("确定性复现（含 dynamics 维度）", () => {
    const onsets = approxGrid(90, 3, 6, 30);
    const ol = onsets.map((_, i) => 0.8 + 0.1 * (i % 2));
    const a = JSON.stringify(
      scoreRhythm({ onsets, onsetLoudness: ol, bpm: 90, beatsPerBar: 3, duration: 6, weights })
    );
    const b = JSON.stringify(
      scoreRhythm({ onsets, onsetLoudness: ol, bpm: 90, beatsPerBar: 3, duration: 6, weights })
    );
    assert.strictEqual(a, b, "含 dynamics 时仍确定可复现");
  });

  // loadWeights 按乐器类型读取权重（需 await，单独内联执行）
  {
    const w = await loadWeights(WEIGHTS_PATH, "percussion");
    assert.strictEqual(w.rhythm.weight, 0.4, "节奏权重 0.40");
    assert.strictEqual(w.tempo.weight, 0.25, "速度权重 0.25");
    assert.strictEqual(w.completeness.weight, 0.2, "完整性权重 0.20");
    assert.strictEqual(w.dynamics.weight, 0.15, "力度权重 0.15");
    console.log("  ✓ loadWeights 按乐器类型返回打击乐权重 0.40/0.25/0.20/0.15");
    passed++;
  }

  console.log(`\n全部 ${passed} 项断言通过 ✓`);
};

main().catch((e) => {
  console.error("测试失败：", e);
  process.exit(1);
});
