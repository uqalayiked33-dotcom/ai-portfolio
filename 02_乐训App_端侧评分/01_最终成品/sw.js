// sw.js — 乐训离线应用壳缓存（Service Worker）
// 缓存应用壳 + 本地内置的 aubio 引擎（WASM 已内嵌于 vendor JS，无网络请求）+ data/ 配置，
// 保证离线 PWA / 零云依赖。
// 注意：SHELL_ASSETS 必须与实际存在的资源保持同步；新增/重命名静态资源时务必同步此清单。
const CACHE = "letrain-shell-v2";

// 显式列出需离线缓存的资源（全部为项目内实际存在的文件，禁止 CDN）
const SHELL_ASSETS = [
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
  // 本地内置的音频分析引擎（WASM 已内嵌，禁止 CDN，随仓库内置）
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

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE).then((cache) => cache.addAll(SHELL_ASSETS)).then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k)))
    ).then(() => self.clients.claim())
  );
});

// 应用壳策略：导航请求优先网络回退缓存；其余缓存优先，缺失时网络回退
self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;
  if (req.mode === "navigate") {
    event.respondWith(fetch(req).catch(() => caches.match("./index.html")));
    return;
  }
  event.respondWith(
    caches.match(req).then((cached) => cached || fetch(req))
  );
});
