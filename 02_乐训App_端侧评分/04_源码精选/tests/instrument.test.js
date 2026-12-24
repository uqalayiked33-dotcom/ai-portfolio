// tests/instrument.test.js
// 乐训 v1 乐器取数口径校验：v1 UI 仅暴露打击乐（设计要求 v0.2，音准属 M2），
// 管乐预设保留在配置中作为 M2 预留。纯 node:assert，零第三方依赖。
import assert from "node:assert";
import { INSTRUMENT_PRESETS } from "../src/instrument/instrument.js";

let passed = 0;
function test(name, fn) {
  fn();
  passed += 1;
  console.log("  ✓ " + name);
}

test("clap 与 table 均存在且为打击乐", () => {
  const clap = INSTRUMENT_PRESETS.find((p) => p.id === "clap");
  const table = INSTRUMENT_PRESETS.find((p) => p.id === "table");
  assert.ok(clap, "应存在 clap 预设");
  assert.ok(table, "应存在 table 预设");
  assert.strictEqual(clap.type, "percussion");
  assert.strictEqual(table.type, "percussion");
});

test("管乐预设（如 trumpet）仍保留为 M2 预留且 type 为 pitched", () => {
  const trumpet = INSTRUMENT_PRESETS.find((p) => p.id === "trumpet");
  assert.ok(trumpet, "v1 仍应保留 trumpet 预设作为 M2 预留");
  assert.strictEqual(trumpet.type, "pitched");
});

test("按 type==='percussion' 过滤后的列表含 clap/table 且不含任何 pitched", () => {
  const uiList = INSTRUMENT_PRESETS.filter((p) => p.type === "percussion");
  const ids = uiList.map((p) => p.id);
  assert.ok(ids.includes("clap"), "UI 列表应包含 clap");
  assert.ok(ids.includes("table"), "UI 列表应包含 table");
  assert.ok(
    uiList.every((p) => p.type !== "pitched"),
    "UI 列表不应包含任何 pitched 项"
  );
});

console.log(`\n所有 instrument 测试通过 ✓ (${passed})`);
