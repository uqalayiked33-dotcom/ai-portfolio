// tests/run.js
// 统一测试入口：直接 `node tests/run.js`，全部通过则退出码 0，否则非 0。
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const __dirname = dirname(fileURLToPath(import.meta.url));
const tests = ["theory.test.js", "scoring.test.js", "features.test.js", "robustness.test.js", "instrument.test.js", "aubio.test.js", "onset-real.test.js", "offline.test.js", "pitch.test.js"];

let failed = 0;
for (const t of tests) {
  const p = join(__dirname, t);
  console.log(`\n=== 运行 ${t} ===`);
  const res = spawnSync(process.execPath, [p], { stdio: "inherit" });
  if (res.status !== 0) failed += 1;
}

if (failed > 0) {
  console.error(`\n${failed} 个测试文件失败`);
  process.exit(1);
}
console.log("\n所有测试套件通过 ✓");
