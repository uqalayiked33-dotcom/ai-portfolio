// src/ui/radar.js
// 乐训 v1 纯 SVG 雷达图组件（ES module，浏览器端，零第三方依赖）
//
// drawRadar(container, dimensions, {labels, max=100})
//   - container: 挂载节点（DOM 元素）
//   - dimensions: { rhythm, speed, completeness, dynamics }，值为 0–max 的分维度分数
//   - labels: 维度中文名映射（可选）
//   - max: 满分数（默认 100）
// 绘制 4 轴雷达图（响应式 viewBox），无 Canvas、无 d3/echarts 等第三方库。

const KEYS = ["rhythm", "speed", "completeness", "dynamics"];
const DEFAULT_LABELS = {
  rhythm: "节奏",
  speed: "速度",
  completeness: "完整",
  dynamics: "力度",
};

export function drawRadar(container, dimensions, opts = {}) {
  if (!container) return;
  const labels = opts.labels || DEFAULT_LABELS;
  const max = typeof opts.max === "number" ? opts.max : 100;

  const cx = 160;
  const cy = 160;
  const R = 120;
  const n = KEYS.length;

  // 各轴角度：从正上方开始，顺时针均分
  const angleOf = (i) => (-Math.PI / 2) + (i * 2 * Math.PI) / n;
  const pointAt = (i, value) => {
    const r = (Math.max(0, Math.min(max, value)) / max) * R;
    const a = angleOf(i);
    return [cx + r * Math.cos(a), cy + r * Math.sin(a)];
  };

  const parts = [];

  // 背景同心环（25/50/75/100）
  for (const ring of [0.25, 0.5, 0.75, 1.0]) {
    const pts = KEYS.map((_, i) => {
      const a = angleOf(i);
      const r = ring * R;
      return `${(cx + r * Math.cos(a)).toFixed(1)},${(cy + r * Math.sin(a)).toFixed(1)}`;
    }).join(" ");
    parts.push(`<polygon points="${pts}" fill="none" stroke="#2a2a4a" stroke-width="1" />`);
  }

  // 轴线与轴标签
  KEYS.forEach((k, i) => {
    const a = angleOf(i);
    const ex = cx + R * Math.cos(a);
    const ey = cy + R * Math.sin(a);
    parts.push(`<line x1="${cx}" y1="${cy}" x2="${ex.toFixed(1)}" y2="${ey.toFixed(1)}" stroke="#2a2a4a" stroke-width="1" />`);
    const lx = cx + (R + 18) * Math.cos(a);
    const ly = cy + (R + 18) * Math.sin(a);
    const anchor = Math.abs(Math.cos(a)) < 0.3 ? "middle" : (Math.cos(a) > 0 ? "start" : "end");
    parts.push(
      `<text x="${lx.toFixed(1)}" y="${(ly + 4).toFixed(1)}" fill="#e8e8f0" font-size="13" text-anchor="${anchor}">${labels[k] || k}</text>`
    );
  });

  // 数据多边形
  const dataPts = KEYS.map((k, i) => {
    const [x, y] = pointAt(i, dimensions ? dimensions[k] : 0);
    return `${x.toFixed(1)},${y.toFixed(1)}`;
  }).join(" ");
  parts.push(`<polygon points="${dataPts}" fill="rgba(233,69,96,0.35)" stroke="#e94560" stroke-width="2" />`);

  // 数据点（含数值标注）
  KEYS.forEach((k, i) => {
    const [x, y] = pointAt(i, dimensions ? dimensions[k] : 0);
    const val = dimensions ? Math.round(dimensions[k] ?? 0) : 0;
    parts.push(`<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="3.5" fill="#e94560" />`);
    const a = angleOf(i);
    const tx = cx + (R + 34) * Math.cos(a);
    const ty = cy + (R + 34) * Math.sin(a);
    const anchor = Math.abs(Math.cos(a)) < 0.3 ? "middle" : (Math.cos(a) > 0 ? "start" : "end");
    parts.push(
      `<text x="${tx.toFixed(1)}" y="${(ty + 4).toFixed(1)}" fill="#e94560" font-size="11" text-anchor="${anchor}">${val}</text>`
    );
  });

  const svg =
    `<svg viewBox="0 0 320 320" width="100%" preserveAspectRatio="xMidYMid meet" role="img" aria-label="四维评分雷达图">` +
    parts.join("") +
    `</svg>`;

  container.innerHTML = svg;
}
