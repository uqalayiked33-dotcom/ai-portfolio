// tests/offline.test.js
// 乐训 M3 离线资源完整性单测（node:assert，零第三方依赖）
// 验证：sw.js 的 SHELL_ASSETS 含 T-M3-3 列出的 20 项且无已删除的 aubio.wasm；
//       vendor/aubio.{esm,cjs} 存在且体积 >150000 字节；manifest 合法且含必填字段；
//       sw.js 的 CACHE 为 letrain-shell-v2。
import assert from "node:assert";
import { readFileSync, existsSync, statSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const __dirname = dirname(fileURLToPath(import.meta.url));
const root = join(__dirname, "..");

let passed = 0;
function test(name, fn) {
  fn();
  passed += 1;
  console.log("  ✓ " + name);
}

console.log("离线资源测试：");

// 从 sw.js 文本中解析 SHELL_ASSETS 引号内的路径列表（仅截取数组区间，避免误匹配 fetch 中的 ./ 路径）
function parseShellAssets() {
  const src = readFileSync(join(root, "sw.js"), "utf8");
  const start = src.indexOf("SHELL_ASSETS");
  const arrStart = src.indexOf("[", start);
  const arrEnd = src.indexOf("];", arrStart);
  const block = src.slice(arrStart, arrEnd);
  const re = /"((?:\.\/)[^"]*)"/g;
  const list = [];
  let m;
  while ((m = re.exec(block)) !== null) list.push(m[1]);
  return list;
}

test("SHELL_ASSETS 含 T-M3-3 列出的全部 20 项", () => {
  const assets = parseShellAssets();
  const expected = [
    "./",
    "./index.html",
    "./manifest.webmanifest",
    "./icon-192.png",
    "./icon-512.png",
    "./sw.js",
    "./src/main.js",
    "./src/theory/theory.js",
    "./src/rhythm/metronome.js",
    "./src/recording/recorder.js",
    "./src/analysis/features.js",
    "./src/analysis/vendor/aubio.esm.js",
    "./src/scoring/rhythm.js",
    "./src/scoring/errors.js",
    "./src/instrument/instrument.js",
    "./src/pwa/db.js",
    "./src/ui/radar.js",
    "./src/ui/timeline.js",
    "./data/weights.json",
    "./data/instruments.json",
  ];
  assert.strictEqual(assets.length, 20, `SHELL_ASSETS 应有 20 项，实际 ${assets.length}`);
  for (const e of expected) {
    assert.ok(assets.includes(e), `SHELL_ASSETS 缺少 ${e}`);
  }
});

test("SHELL_ASSETS 不含已删除的占位 ./src/analysis/vendor/aubio.wasm", () => {
  const assets = parseShellAssets();
  assert.ok(!assets.includes("./src/analysis/vendor/aubio.wasm"), "不应再缓存已删除的 aubio.wasm 占位");
});

test("vendor/aubio.esm.js 与 aubio.cjs 存在且字节数 >150000", () => {
  for (const f of ["src/analysis/vendor/aubio.esm.js", "src/analysis/vendor/aubio.cjs"]) {
    const p = join(root, f);
    assert.ok(existsSync(p), `${f} 应存在`);
    const size = statSync(p).size;
    assert.ok(size > 150000, `${f} 字节数应 >150000，实际 ${size}`);
  }
});

test("manifest.webmanifest 为合法 JSON 且含 name/start_url/display", () => {
  const p = join(root, "manifest.webmanifest");
  assert.ok(existsSync(p), "manifest.webmanifest 应存在");
  const m = JSON.parse(readFileSync(p, "utf8"));
  assert.ok(typeof m.name === "string" && m.name.length > 0, "应含 name");
  assert.ok(typeof m.start_url === "string" && m.start_url.length > 0, "应含 start_url");
  assert.ok(typeof m.display === "string" && m.display.length > 0, "应含 display");
});

test("sw.js 的 CACHE 为 letrain-shell-v2", () => {
  const src = readFileSync(join(root, "sw.js"), "utf8");
  const m = src.match(/const\s+CACHE\s*=\s*"([^"]*)"/);
  assert.ok(m, "应声明 CACHE 常量");
  assert.strictEqual(m[1], "letrain-shell-v2", "CACHE 应为 letrain-shell-v2");
});

console.log(`\n全部通过：${passed} 项`);
