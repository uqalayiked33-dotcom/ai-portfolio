// src/ui/timeline.js
// 乐训 v1 错误时间轴组件（ES module，浏览器端，零第三方依赖）
//
// renderTimeline(container, { errors, duration, audioBlob })
//   - container: 挂载节点
//   - errors: ErrorItem[]（见 src/scoring/errors.js），时间戳单位秒
//   - duration: 音频时长（秒）
//   - audioBlob: 录音 Blob，用于点击 marker 回放对应片段
// 在时间轴上标注每个错误（早/晚/漏/多/力度），点击定位并播放 ±0.5s 窗口。

const TYPE_COLOR = {
  timing: "#e94560",   // 早/晚（跟拍偏差）
  miss: "#ff7f50",     // 漏拍
  extra: "#ffb74d",    // 多拍（误触发）
  dynamics: "#4fc3f7", // 力度不一致
};

const TYPE_LABEL = {
  timing: "偏差",
  miss: "漏拍",
  extra: "多拍",
  dynamics: "力度",
};

export function renderTimeline(container, { errors = [], duration = 0, audioBlob = null } = {}) {
  if (!container) return;
  const dur = duration > 0 ? duration : Math.max(1, ...errors.map((e) => e.time || 0)) + 0.5;

  // 单例 <audio>（复用，避免多次创建）
  let audio = container._leTrainAudio || null;
  if (audioBlob) {
    if (!audio) {
      audio = document.createElement("audio");
      container._leTrainAudio = audio;
    }
    if (audio._blobUrl !== audioBlob) {
      if (audio.src) URL.revokeObjectURL(audio.src);
      audio.src = URL.createObjectURL(audioBlob);
      audio._blobUrl = audioBlob;
    }
  }

  const onMarkerClick = (err) => {
    if (!audio) return;
    const start = Math.max(0, err.time - 0.5);
    const end = err.time + 0.5;
    audio.currentTime = start;
    const stopAt = (e) => {
      if (audio.currentTime >= end) {
        audio.pause();
        audio.removeEventListener("timeupdate", stopAt);
      }
    };
    audio.removeEventListener("timeupdate", stopAt);
    audio.addEventListener("timeupdate", stopAt);
    audio.play().catch(() => {});
  };

  const barW = 100; // 百分比布局
  const markers = errors
    .slice()
    .sort((a, b) => a.time - b.time)
    .map((e) => {
      const left = Math.max(0, Math.min(barW, (e.time / dur) * barW));
      const color = TYPE_COLOR[e.type] || "#888";
      const title =
        `${TYPE_LABEL[e.type] || e.type} @ ${e.time.toFixed(2)}s` +
        (e.type === "timing" ? `（${e.direction === "early" ? "早" : "晚"} ${e.magnitudeMs}ms）` : "") +
        (e.type === "dynamics" ? `（${e.direction === "louder" ? "偏强" : "偏弱"} ${Math.round((e.magnitudeMs || 0) * 100)}%）` : "");
      return (
        `<div class="tl-marker" style="left:${left}%;background:${color}"` +
        ` title="${title}" role="button" tabindex="0" data-time="${e.time}"></div>`
      );
    })
    .join("");

  const legend = Object.entries(TYPE_LABEL)
    .map(([k, v]) => `<span class="tl-legend"><i style="background:${TYPE_COLOR[k]}"></i>${v}</span>`)
    .join("");

  container.innerHTML =
    `<div class="tl-track">` +
    `<div class="tl-fill"></div>${markers}` +
    `</div>` +
    `<div class="tl-legend-row">${legend}</div>` +
    `<div class="tl-hint">点击标记回放 ±0.5s 片段（共 ${errors.length} 处）</div>`;

  // 绑定点击/键盘事件
  container.querySelectorAll(".tl-marker").forEach((m) => {
    const handler = () => {
      const t = parseFloat(m.getAttribute("data-time"));
      const err = errors.find((e) => Math.abs(e.time - t) < 1e-6);
      if (err) onMarkerClick(err);
    };
    m.addEventListener("click", handler);
    m.addEventListener("keydown", (ev) => {
      if (ev.key === "Enter" || ev.key === " ") handler();
    });
  });
}
