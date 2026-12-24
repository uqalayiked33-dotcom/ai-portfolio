import json

with open('extracted_map_bg_b64.txt', 'r', encoding='utf-8') as f:
    map_bg_b64 = f.read().strip()

with open('extracted_diorama_scenes.json', 'r', encoding='utf-8') as f:
    scenes_diorama_dict = json.load(f)

with open('hero_b64.json', 'r', encoding='utf-8') as f:
    hero_diorama_dict = json.load(f)

with open('full_25_nodes.json', 'r', encoding='utf-8') as f:
    nodes_data = json.load(f)

with open('extracted_drawer_data.json', 'r', encoding='utf-8') as f:
    drawer_data = json.load(f)

coords_map = {
    "humen_1840": (865, 665),
    "tianjing_1851": (755, 635),
    "yangwu_wuxu_1898": (1020, 310),
    "xinhai_1911": (910, 490),
    "mayfourth_1919": (960, 270),
    "gmd_first_1924": (840, 620),
    "cpc_first_1921": (1095, 480),
    "nanchang_1927": (965, 530),
    "baci_1927": (895, 510),
    "jinggangshan_1928": (940, 565),
    "gutian_1929": (1000, 580),
    "zunyi_1935": (765, 535),
    "wayaobao_1935": (805, 360),
    "luochuan_1937": (820, 390),
    "chijiuzhan_1938": (790, 345),
    "zhengfeng_qida_1945": (835, 340),
    "chongqing_1945": (770, 485),
    "tudi_dabieshan_1947": (920, 445),
    "xibaipo_1949": (935, 325),
    "kaiguo_1949": (1010, 260),
    "yihuasangai_1956": (1075, 240),
    "sanzhong_1978": (975, 310),
    "shierd_shisand_1982": (945, 290),
    "nanfang_1992": (910, 650),
    "xindai_2026": (650, 380)
}

for n in nodes_data:
    if n['id'] in coords_map:
        n['x'], n['y'] = coords_map[n['id']]

html_c = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>【方案C·全屏纪录片沉浸剧场】考研史纲全景时空沙盘</title>
  <style>
    :root {
      --bg-dark: #07090e;
      --bg-surface: #0c1018;
      --bg-card: rgba(13, 18, 28, 0.96);
      --border-tactical: rgba(212, 175, 55, 0.35);
      --border-subtle: rgba(255, 255, 255, 0.12);
      --red-tactical: #d32f2f;
      --gold-bright: #ffd700;
      --gold-tactical: #d4af37;
      --gold-glow: rgba(255, 215, 0, 0.45);
      --text-main: #f3f4f6;
      --text-sub: #9ca3af;
      --font-headline: "STKaiti", "KaiTi", "SimSun", "Songti SC", Georgia, serif;
      --font-sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "PingFang SC", sans-serif;
    }

    * {
      box-sizing: border-box;
      margin: 0;
      padding: 0;
      user-select: none;
    }

    body, html {
      width: 100%;
      height: 100%;
      overflow: hidden;
      background: var(--bg-dark);
      font-family: var(--font-sans);
      color: var(--text-main);
    }

    /* === 纯净沙盘大地图图层 === */
    #map-container {
      position: absolute;
      top: 0;
      left: 0;
      width: 100%;
      height: 100%;
      transition: opacity 0.4s ease, transform 0.4s ease;
      z-index: 10;
    }

    #map-container.hidden-stage {
      opacity: 0;
      transform: scale(0.96);
      pointer-events: none;
    }

    /* 顶部悬浮战术 HUD (开局纯净) */
    #hud-topbar {
      position: absolute;
      top: 14px;
      left: 20px;
      right: 20px;
      height: 46px;
      z-index: 20;
      display: flex;
      align-items: center;
      justify-content: space-between;
      pointer-events: none;
    }

    .hud-pill {
      pointer-events: auto;
      background: rgba(10, 14, 22, 0.88);
      border: 1px solid var(--border-tactical);
      backdrop-filter: blur(14px);
      box-shadow: 0 8px 24px rgba(0, 0, 0, 0.7);
      border-radius: 24px;
      display: flex;
      align-items: center;
      padding: 4px 14px;
      gap: 10px;
    }

    .hud-star {
      color: var(--gold-bright);
      font-size: 14px;
      text-shadow: 0 0 8px var(--gold-glow);
    }

    .hud-title {
      font-family: var(--font-headline);
      font-size: 14px;
      font-weight: 700;
      background: linear-gradient(90deg, #fff, var(--gold-bright));
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
    }

    .act-pill-btn {
      background: transparent;
      border: none;
      color: var(--text-sub);
      font-size: 11px;
      padding: 4px 10px;
      border-radius: 14px;
      cursor: pointer;
      transition: all 0.2s ease;
    }

    .act-pill-btn:hover {
      color: #fff;
    }

    .act-pill-btn.active {
      background: linear-gradient(135deg, var(--gold-bright), #b8860b);
      color: #111;
      font-weight: 700;
    }

    .hud-btn {
      background: rgba(255, 255, 255, 0.06);
      border: 1px solid var(--border-subtle);
      color: var(--text-sub);
      font-size: 11px;
      padding: 3px 9px;
      border-radius: 12px;
      cursor: pointer;
    }

    .hud-btn:hover {
      background: rgba(212, 175, 55, 0.2);
      color: var(--gold-bright);
    }

    #map-viewport {
      width: 100%;
      height: 100%;
      overflow: hidden;
      cursor: grab;
      background: #0b0e14;
    }

    #sandtable-svg {
      width: 100%;
      height: 100%;
      transform-origin: 0 0;
      transition: transform 0.05s ease-out;
    }

    .campaign-route-line {
      fill: none;
      stroke-linecap: round;
      stroke-linejoin: round;
    }

    /* 精致微型兵旗 (绝无大黑块) */
    .tactical-flag-pin {
      cursor: pointer;
    }

    .pin-inner {
      transform-origin: 0 0;
      transition: transform 0.25s cubic-bezier(0.34, 1.56, 0.64, 1);
    }

    .tactical-flag-pin:hover .pin-inner {
      transform: scale(1.22);
    }

    .pin-pulse-gold {
      animation: pulseGold 2.2s infinite ease-out;
      transform-origin: center;
    }

    @keyframes pulseGold {
      0% { r: 6; opacity: 0.9; stroke-width: 1.5; }
      100% { r: 24; opacity: 0; stroke-width: 0.5; }
    }

    .pin-text-label {
      font-family: var(--font-headline);
      font-size: 10px;
      font-weight: 600;
      fill: #ffd700;
      text-shadow: 0 1px 3px rgba(0, 0, 0, 0.9);
      pointer-events: none;
    }

    /* === 方案 C 核心：全屏沉浸时代历史剧场 (#fullscreen-theater) === */
    #fullscreen-theater {
      position: absolute;
      top: 0;
      left: 0;
      width: 100%;
      height: 100%;
      background: radial-gradient(circle at 50% 30%, #111726 0%, #06080d 100%);
      z-index: 50;
      display: none;
      flex-direction: column;
      opacity: 0;
      transition: opacity 0.4s ease;
      overflow: hidden;
    }

    #fullscreen-theater.active {
      display: flex;
      opacity: 1;
    }

    /* 剧场顶部导航栏 */
    .theater-top-bar {
      height: 60px;
      padding: 0 28px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      border-bottom: 1px solid var(--border-tactical);
      background: rgba(8, 12, 20, 0.9);
      backdrop-filter: blur(12px);
      box-shadow: 0 4px 20px rgba(0, 0, 0, 0.8);
    }

    .theater-title-group {
      display: flex;
      align-items: center;
      gap: 14px;
    }

    .theater-seq-tag {
      background: var(--red-tactical);
      color: #fff;
      font-size: 12px;
      font-weight: 700;
      padding: 3px 10px;
      border-radius: 4px;
      letter-spacing: 0.5px;
    }

    .theater-main-title {
      font-family: var(--font-headline);
      font-size: 1.45rem;
      font-weight: 700;
      color: var(--gold-bright);
      text-shadow: 0 0 12px var(--gold-glow);
    }

    .theater-location-tag {
      font-size: 12px;
      color: var(--text-sub);
      background: rgba(255, 255, 255, 0.08);
      padding: 2px 8px;
      border-radius: 4px;
    }

    /* 极为醒目的返回大地图按钮 */
    .theater-back-btn {
      background: linear-gradient(135deg, var(--gold-bright), #b8860b);
      border: none;
      color: #111;
      font-size: 13px;
      font-weight: 700;
      padding: 8px 22px;
      border-radius: 20px;
      cursor: pointer;
      display: flex;
      align-items: center;
      gap: 8px;
      box-shadow: 0 0 16px var(--gold-glow);
      transition: all 0.2s ease;
    }

    .theater-back-btn:hover {
      transform: scale(1.05);
      background: #fff;
    }

    /* 剧场主舞台 (左右分开展台) */
    .theater-main-stage {
      flex: 1;
      display: grid;
      grid-template-columns: 52% 48%;
      overflow: hidden;
    }

    /* 左侧：巨幅双 3D 展位微缩舞台 */
    .theater-left-exhibit {
      padding: 20px 24px;
      display: flex;
      flex-direction: column;
      gap: 16px;
      overflow-y: auto;
      background: rgba(0, 0, 0, 0.3);
      border-right: 1px solid var(--border-tactical);
    }

    .theater-diorama-card {
      background: rgba(14, 20, 32, 0.85);
      border: 1.5px solid var(--border-tactical);
      border-radius: 12px;
      overflow: hidden;
      box-shadow: 0 12px 36px rgba(0, 0, 0, 0.8);
      position: relative;
    }

    .theater-diorama-img-wrap {
      width: 100%;
      height: 250px;
      background: #000;
      position: relative;
      cursor: zoom-in;
    }

    .theater-diorama-img-wrap img {
      width: 100%;
      height: 100%;
      object-fit: cover;
      transition: transform 0.4s ease;
    }

    .theater-diorama-img-wrap:hover img {
      transform: scale(1.03);
    }

    .theater-diorama-meta {
      padding: 10px 16px;
      background: rgba(10, 14, 22, 0.95);
      border-top: 1px solid var(--border-subtle);
      display: flex;
      align-items: center;
      justify-content: space-between;
    }

    .theater-diorama-label {
      font-size: 13px;
      font-weight: 700;
      color: var(--gold-bright);
    }

    .theater-diorama-desc {
      font-size: 12px;
      color: var(--text-sub);
    }

    /* 右侧：主角亲述与考研案卷长廊 */
    .theater-right-dossier {
      padding: 24px 28px;
      overflow-y: auto;
      display: flex;
      flex-direction: column;
      gap: 18px;
    }

    /* 主角专属亲历口述大横幅 */
    .theater-speech-banner {
      background: rgba(212, 175, 55, 0.1);
      border: 1.5px solid var(--border-tactical);
      border-radius: 10px;
      padding: 16px 20px;
      display: flex;
      flex-direction: column;
      gap: 10px;
      box-shadow: 0 8px 24px rgba(0, 0, 0, 0.5);
    }

    .speech-banner-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
    }

    .speech-hero-title {
      font-size: 14px;
      font-weight: 700;
      color: var(--gold-bright);
      display: flex;
      align-items: center;
      gap: 8px;
    }

    .theater-quote-text {
      font-family: var(--font-headline);
      font-size: 14px;
      line-height: 1.7;
      color: #fef08a;
      font-style: italic;
    }

    /* 四维考点解析长卷 */
    .theater-section-block {
      background: rgba(255, 255, 255, 0.03);
      border: 1px solid var(--border-subtle);
      border-radius: 8px;
      padding: 14px 18px;
    }

    .theater-section-head {
      font-size: 13px;
      font-weight: 700;
      color: var(--gold-bright);
      margin-bottom: 8px;
      border-bottom: 1px solid rgba(212, 175, 55, 0.2);
      padding-bottom: 5px;
    }

    .theater-section-content {
      font-size: 13px;
      line-height: 1.65;
      color: #e5e7eb;
    }

    /* 闯关答题模块 */
    .theater-quiz-block {
      background: rgba(14, 20, 32, 0.9);
      border: 1.5px solid var(--border-tactical);
      border-radius: 10px;
      padding: 16px 20px;
    }

    .quiz-options-grid {
      display: flex;
      flex-direction: column;
      gap: 8px;
      margin-top: 10px;
    }

    .quiz-btn {
      background: rgba(255, 255, 255, 0.04);
      border: 1px solid var(--border-subtle);
      border-radius: 6px;
      padding: 8px 12px;
      text-align: left;
      color: var(--text-sub);
      font-size: 12px;
      cursor: pointer;
      transition: all 0.2s;
    }

    .quiz-btn:hover {
      background: rgba(255, 255, 255, 0.08);
      color: #fff;
    }

    .quiz-btn.correct {
      background: rgba(16, 185, 129, 0.2) !important;
      border-color: #10b981 !important;
      color: #34d399 !important;
      font-weight: 700;
    }

    .quiz-btn.wrong {
      background: rgba(239, 68, 68, 0.2) !important;
      border-color: #ef4444 !important;
      color: #f87171 !important;
    }

    .quiz-feedback {
      margin-top: 10px;
      padding: 8px 12px;
      border-radius: 6px;
      font-size: 12px;
      line-height: 1.5;
      display: none;
    }

    /* 灯箱大图 */
    #image-lightbox-modal {
      position: fixed;
      top: 0;
      left: 0;
      width: 100%;
      height: 100%;
      background: rgba(0, 0, 0, 0.92);
      backdrop-filter: blur(12px);
      z-index: 300;
      display: none;
      align-items: center;
      justify-content: center;
      flex-direction: column;
    }

    #image-lightbox-modal.active {
      display: flex;
    }

    .lightbox-img-wrap {
      max-width: 90vw;
      max-height: 80vh;
      border: 2px solid var(--gold-tactical);
      border-radius: 8px;
      overflow: hidden;
    }

    .lightbox-img-wrap img {
      width: 100%;
      height: 100%;
      object-fit: contain;
      display: block;
    }

    .lightbox-close-btn {
      position: absolute;
      top: 24px;
      right: 28px;
      background: transparent;
      border: none;
      color: #fff;
      font-size: 32px;
      cursor: pointer;
    }

    /* 专题模态框 */
    #compendium-drawer {
      position: fixed;
      top: 0;
      left: 0;
      width: 100%;
      height: 100%;
      background: rgba(0, 0, 0, 0.75);
      backdrop-filter: blur(8px);
      z-index: 200;
      display: none;
      align-items: center;
      justify-content: center;
    }

    #compendium-drawer.active {
      display: flex;
    }

    .compendium-modal-box {
      width: 900px;
      max-width: 95vw;
      height: 80vh;
      background: var(--bg-surface);
      border: 1.5px solid var(--border-tactical);
      border-radius: 12px;
      display: flex;
      flex-direction: column;
      overflow: hidden;
    }

    .compendium-modal-header {
      padding: 12px 20px;
      background: rgba(0, 0, 0, 0.5);
      border-bottom: 1px solid var(--border-tactical);
      display: flex;
      align-items: center;
      justify-content: space-between;
    }

    .compendium-tabs-nav {
      display: flex;
      align-items: center;
      gap: 8px;
      padding: 8px 20px;
      background: rgba(0, 0, 0, 0.3);
      border-bottom: 1px solid var(--border-subtle);
    }

    .compendium-tab-btn {
      background: transparent;
      border: 1px solid var(--border-subtle);
      color: var(--text-sub);
      font-size: 12px;
      padding: 5px 12px;
      border-radius: 4px;
      cursor: pointer;
    }

    .compendium-tab-btn.active {
      background: var(--red-tactical);
      color: #fff;
      border-color: var(--gold-bright);
      font-weight: 700;
    }

    .compendium-tab-body {
      flex: 1;
      overflow-y: auto;
      padding: 20px;
    }

    .dossier-table {
      width: 100%;
      border-collapse: collapse;
      font-size: 13px;
    }

    .dossier-table th, .dossier-table td {
      border: 1px solid rgba(255, 255, 255, 0.12);
      padding: 8px 10px;
      text-align: left;
    }

    .dossier-table th {
      background: rgba(212, 175, 55, 0.15);
      color: var(--gold-bright);
    }

    #app-toast {
      position: fixed;
      bottom: 24px;
      left: 50%;
      transform: translateX(-50%);
      background: rgba(14, 22, 34, 0.95);
      border: 1px solid var(--gold-tactical);
      color: #fff;
      font-size: 12px;
      padding: 7px 18px;
      border-radius: 20px;
      box-shadow: 0 6px 20px rgba(0, 0, 0, 0.8);
      z-index: 400;
      display: none;
    }
  </style>
</head>
<body>

  <!-- 大地图容器图层 -->
  <div id="map-container">
    <!-- 顶部 HUD -->
    <div id="hud-topbar">
      <div class="hud-pill">
        <span class="hud-star">★</span>
        <span class="hud-title">史纲全景时空沙盘 · 方案C</span>
      </div>

      <div class="hud-pill">
        <button class="act-pill-btn active" id="act-btn-1" onclick="switchAct(1)">Ⅰ 寻路篇 (01-06)</button>
        <button class="act-pill-btn" id="act-btn-2" onclick="switchAct(2)">Ⅱ 破局篇 (07-21)</button>
        <button class="act-pill-btn" id="act-btn-3" onclick="switchAct(3)">Ⅲ 开新篇 (22-25)</button>
      </div>

      <div class="hud-pill">
        <button class="hud-btn" onclick="openCompendium('meetings')">🏛️ 会议库</button>
        <button class="hud-btn" onclick="openCompendium('works')">📚 著作库</button>
        <button class="hud-btn" onclick="openCompendium('land')">🌾 土地库</button>
        <button class="hud-btn" onclick="resetMapView()">🔄 视野复位</button>
        <span style="font-family:monospace; color:var(--gold-bright); font-size:11px;" id="hud-score">0 pts</span>
      </div>
    </div>

    <!-- 地图视口 -->
    <div id="map-viewport">
      <svg id="sandtable-svg" viewBox="0 0 1376 768" preserveAspectRatio="xMidYMid slice">
        <defs>
          <filter id="parchment-filter" x="0%" y="0%" width="100%" height="100%">
            <feColorMatrix type="matrix" values="
              1.05 0.05 0.00 0.00 0.02
              0.05 0.95 0.00 0.00 0.01
              0.00 0.00 0.85 0.00 0.00
              0.00 0.00 0.00 1.00 0.00" />
          </filter>
        </defs>

        <image href="MAP_BG_PLACEHOLDER" width="1376" height="768" filter="url(#parchment-filter)" />
        <g id="campaign-routes-layer"></g>
        <g id="campaign-pins-layer"></g>
      </svg>
    </div>
  </div>

  <!-- 全屏沉浸时代历史剧场 (#fullscreen-theater) -->
  <div id="fullscreen-theater">
    <!-- 剧场顶部导航条 -->
    <div class="theater-top-bar">
      <div class="theater-title-group">
        <span class="theater-seq-tag" id="theater-seq-tag">据点 01 / 25 · 第 1 幕</span>
        <h2 class="theater-main-title" id="theater-main-title">虎门销烟与鸦片战争</h2>
        <span class="theater-location-tag" id="theater-location-tag">广东·虎门</span>
      </div>

      <!-- 一键返回战略大地图 -->
      <button class="theater-back-btn" onclick="exitTheaterToMap()">
        <span>✕</span>
        <span>返回战略沙盘大地图</span>
      </button>
    </div>

    <!-- 剧场主舞台 (左右分开：左巨幅3D，右长篇案卷) -->
    <div class="theater-main-stage">
      <!-- 左侧：巨幅双 3D 展位微缩舞台 -->
      <div class="theater-left-exhibit">
        <!-- 3D 战场微缩沙盘 -->
        <div class="theater-diorama-card">
          <div class="theater-diorama-img-wrap" onclick="zoomTheaterScene()">
            <img id="theater-scene-img" src="" alt="战役沙盘">
          </div>
          <div class="theater-diorama-meta">
            <span class="theater-diorama-label" id="theater-scene-label">★ 3D 微缩战役沙盘模型</span>
            <span class="theater-diorama-desc">点击可全屏 4K 超清鉴赏</span>
          </div>
        </div>

        <!-- 时代主角 3D 肖像微缩雕塑 -->
        <div class="theater-diorama-card">
          <div class="theater-diorama-img-wrap" onclick="zoomTheaterHero()">
            <img id="theater-hero-img" src="" alt="主角 3D 雕塑">
          </div>
          <div class="theater-diorama-meta">
            <span class="theater-diorama-label" id="theater-hero-label" style="color:var(--gold-bright);">👤 时代主角 3D 肖像微缩雕塑</span>
            <span class="theater-diorama-desc" id="theater-hero-costume-desc">时代装束与历史风貌</span>
          </div>
        </div>
      </div>

      <!-- 右侧：主角亲述与考研案卷长廊 -->
      <div class="theater-right-dossier">
        <!-- 主角第一人称亲述横幅 -->
        <div class="theater-speech-banner">
          <div class="speech-banner-header">
            <span class="speech-hero-title">
              <span>🎙️ 历史主角亲历口述 ·</span>
              <span id="theater-speech-name">林则徐</span>
            </span>
            <button class="hud-btn" onclick="speakTheaterQuote()" style="background:rgba(255,215,0,0.15); border-color:var(--gold-bright); color:var(--gold-bright);">
              <span>🔊</span>
              <span>聆听口述原声</span>
            </button>
          </div>
          <p class="theater-quote-text" id="theater-speech-quote">“若鸦片一日未绝，本大臣一日不回！”</p>
        </div>

        <!-- 四维历史大纲因果 -->
        <div class="theater-section-block">
          <div class="theater-section-head">⚠️ 【时代危局】历史背景</div>
          <p class="theater-section-content" id="theater-crisis-text"></p>
        </div>

        <div class="theater-section-block">
          <div class="theater-section-head">⚡ 【历史抉择】领袖决断</div>
          <p class="theater-section-content" id="theater-decision-text"></p>
        </div>

        <div class="theater-section-block">
          <div class="theater-section-head">🔄 【成败因果】深层推演</div>
          <p class="theater-section-content" id="theater-result-text"></p>
        </div>

        <div class="theater-section-block" style="border-color: rgba(239, 68, 68, 0.4); background: rgba(239, 68, 68, 0.05);">
          <div class="theater-section-head" style="color:#f87171;">🚨 【考研命题高频陷阱预警】</div>
          <p class="theater-section-content" id="theater-traps-text" style="color:#fca5a5;"></p>
        </div>

        <div class="theater-section-block" style="border-color: rgba(255, 215, 0, 0.4); background: rgba(255, 215, 0, 0.05);">
          <div class="theater-section-head" style="color:var(--gold-bright);">🏆 官方大题提分金句背诵</div>
          <p class="theater-section-content" id="theater-gold-text" style="font-weight:700; color:#fef08a;"></p>
        </div>

        <!-- 考研真题即时检验卡片 -->
        <div class="theater-quiz-block">
          <div style="font-size:13px; font-weight:700; color:var(--gold-bright);" id="theater-quiz-q">⚔️ 考研实战真题检验:</div>
          <div class="quiz-options-grid" id="theater-quiz-options"></div>
          <div class="quiz-feedback" id="theater-quiz-feedback"></div>
        </div>
      </div>
    </div>
  </div>

  <!-- 专题模态框 -->
  <div id="compendium-drawer" onclick="closeCompendiumOnBackdrop(event)">
    <div class="compendium-modal-box">
      <div class="compendium-modal-header">
        <h3 style="font-family:var(--font-headline); font-size:1.2rem; color:var(--gold-bright);">★ 考研史纲核心专题知识总库</h3>
        <button class="hud-btn" onclick="closeCompendium()">✕</button>
      </div>
      <div class="compendium-tabs-nav">
        <button class="compendium-tab-btn active" id="tab-btn-meetings" onclick="switchCompendiumTab('meetings')">🏛️ 历次重要党史会议</button>
        <button class="compendium-tab-btn" id="tab-btn-works" onclick="switchCompendiumTab('works')">📚 领袖核心经典著作</button>
        <button class="compendium-tab-btn" id="tab-btn-land" onclick="switchCompendiumTab('land')">🌾 土地政策历史演变</button>
      </div>
      <div class="compendium-tab-body" id="compendium-tab-body"></div>
    </div>
  </div>

  <!-- 灯箱大图 -->
  <div id="image-lightbox-modal" onclick="closeLightbox()">
    <button class="lightbox-close-btn" onclick="closeLightbox()">✕</button>
    <div class="lightbox-img-wrap" onclick="event.stopPropagation()">
      <img id="lightbox-img" src="" alt="大图鉴赏">
    </div>
  </div>

  <div id="app-toast"></div>

  <script>
    const DIORAMA_DATA = SCENES_DIORAMA_PLACEHOLDER;
    const HERO_DIORAMA_DATA = HERO_DIORAMA_PLACEHOLDER;
    const NODES = NODES_DATA_PLACEHOLDER;
    const DRAWER_DATA = DRAWER_DATA_PLACEHOLDER;

    let currentNodeId = 'humen_1840';
    let currentAct = 1;
    let unlockedNodes = new Set(['humen_1840']);
    let score = 0;

    let mapScale = 1;
    let mapPanX = 0;
    let mapPanY = 0;
    let isDragging = false;
    let startDragX = 0;
    let startDragY = 0;

    function initMapPanZoom() {
      const viewport = document.getElementById('map-viewport');
      viewport.addEventListener('mousedown', (e) => {
        if (e.target.closest('.tactical-flag-pin')) return;
        isDragging = true;
        viewport.style.cursor = 'grabbing';
        startDragX = e.clientX - mapPanX;
        startDragY = e.clientY - mapPanY;
      });

      window.addEventListener('mousemove', (e) => {
        if (!isDragging) return;
        mapPanX = e.clientX - startDragX;
        mapPanY = e.clientY - startDragY;
        applyMapTransform();
      });

      window.addEventListener('mouseup', () => {
        isDragging = false;
        viewport.style.cursor = 'grab';
      });

      viewport.addEventListener('wheel', (e) => {
        e.preventDefault();
        const factor = e.deltaY < 0 ? 1.1 : 0.9;
        mapScale = Math.min(Math.max(mapScale * factor, 0.7), 2.8);
        applyMapTransform();
      }, { passive: false });
    }

    function applyMapTransform() {
      const svg = document.getElementById('sandtable-svg');
      if (svg) svg.style.transform = `translate(${mapPanX}px, ${mapPanY}px) scale(${mapScale})`;
    }

    function resetMapView() {
      mapScale = 1;
      mapPanX = 0;
      mapPanY = 0;
      applyMapTransform();
      showToast('地图视野已重置居中');
    }

    function renderMapElements() {
      const routesLayer = document.getElementById('campaign-routes-layer');
      const pinsLayer = document.getElementById('campaign-pins-layer');

      let routesHtml = '';
      const act1 = NODES.filter(n => n.act === 1);
      const act2 = NODES.filter(n => n.act === 2);
      const act3 = NODES.filter(n => n.act === 3);

      function buildPath(arr) {
        return arr.reduce((acc, curr, i) => i === 0 ? `M ${curr.x} ${curr.y}` : `${acc} L ${curr.x} ${curr.y}`, '');
      }

      routesHtml += `<path d="${buildPath(act1)}" class="campaign-route-line" stroke="#ffd700" stroke-width="1.8" stroke-dasharray="4,6" opacity="0.7" />`;
      routesHtml += `<path d="${buildPath(act2)}" class="campaign-route-line" stroke="#ef4444" stroke-width="2.2" stroke-dasharray="5,4" opacity="0.8" />`;
      routesHtml += `<path d="${buildPath(act3)}" class="campaign-route-line" stroke="#3b82f6" stroke-width="1.8" stroke-dasharray="4,6" opacity="0.7" />`;
      routesLayer.innerHTML = routesHtml;

      let pinsHtml = '';
      NODES.forEach((node, index) => {
        const isCurrent = node.id === currentNodeId;
        const seq = String(index + 1).padStart(2, '0');
        const flagColor = node.act === 1 ? '#d4af37' : (node.act === 2 ? '#d32f2f' : '#2563eb');

        pinsHtml += `
          <g class="tactical-flag-pin ${isCurrent ? 'active' : ''}" 
             id="pin-${node.id}" 
             transform="translate(${node.x}, ${node.y})"
             onclick="enterTheaterForNode('${node.id}')">
            
            <circle cx="0" cy="0" r="8" fill="none" stroke="${flagColor}" class="pin-pulse-gold" />
            
            <g class="pin-inner">
              <line x1="0" y1="0" x2="0" y2="-22" stroke="#f3f4f6" stroke-width="1.8" stroke-linecap="round" />
              <path d="M 0 -22 L 18 -17 L 0 -11 Z" fill="${flagColor}" stroke="#ffd700" stroke-width="1" />
              <text x="5" y="-15" font-size="7" font-weight="bold" fill="#ffffff" font-family="monospace">${seq}</text>
              <text x="0" y="12" class="pin-text-label" text-anchor="middle">
                ${node.year} ${node.title.slice(0, 4)}
              </text>
            </g>
          </g>
        `;
      });
      pinsLayer.innerHTML = pinsHtml;
    }

    /* 方案 C 核心：点击节点穿越进入全屏时代历史剧场 */
    function enterTheaterForNode(nodeId) {
      const node = NODES.find(n => n.id === nodeId);
      if (!node) return;

      currentNodeId = nodeId;
      unlockedNodes.add(nodeId);
      currentAct = node.act;

      const nodeIdx = NODES.findIndex(n => n.id === nodeId);
      const sceneB64 = DIORAMA_DATA[node.scene_img_key] || DIORAMA_DATA['humen'];
      const heroData = HERO_DIORAMA_DATA[node.hero_img_key] || HERO_DIORAMA_DATA['mao_1928_1935'];

      // 填充剧场内容
      document.getElementById('theater-seq-tag').textContent = `据点 ${String(nodeIdx + 1).padStart(2, '0')} / 25 · 第 ${node.act} 幕`;
      document.getElementById('theater-main-title').textContent = `${node.year} · ${node.title}`;
      document.getElementById('theater-location-tag').textContent = `📍 ${node.location}`;

      document.getElementById('theater-scene-img').src = sceneB64;
      document.getElementById('theater-scene-label').textContent = `★ 3D 微缩战役沙盘: ${node.location}`;

      document.getElementById('theater-hero-img').src = heroData.b64;
      document.getElementById('theater-hero-label').textContent = `👤 ${heroData.title}`;
      document.getElementById('theater-hero-costume-desc').textContent = `${heroData.desc}`;

      document.getElementById('theater-speech-name').textContent = `${node.hero_name}`;
      document.getElementById('theater-speech-quote').textContent = `“${node.hero_first_person_quote}”`;

      document.getElementById('theater-crisis-text').textContent = node.cause_crisis;
      document.getElementById('theater-decision-text').textContent = node.cause_decision;
      document.getElementById('theater-result-text').textContent = node.cause_result;
      document.getElementById('theater-traps-text').textContent = node.exam_traps;
      document.getElementById('theater-gold-text').textContent = node.gold_quote;

      renderTheaterQuiz(node);

      // 切换视图：大地图虚化淡出，全屏沉浸剧场展开！
      document.getElementById('map-container').classList.add('hidden-stage');
      const theater = document.getElementById('fullscreen-theater');
      theater.classList.add('active');
    }

    /* 一键退出全屏剧场返回战略沙盘大地图 */
    function exitTheaterToMap() {
      const theater = document.getElementById('fullscreen-theater');
      theater.classList.remove('active');
      document.getElementById('map-container').classList.remove('hidden-stage');
      showToast('已返回中国历史战略沙盘');
    }

    function renderTheaterQuiz(node) {
      const qEl = document.getElementById('theater-quiz-q');
      const optGrid = document.getElementById('theater-quiz-options');
      const fbBox = document.getElementById('theater-quiz-feedback');

      qEl.textContent = `⚔️ 考研实战真题检验: ${node.question}`;
      fbBox.style.display = 'none';

      let html = '';
      node.options.forEach((opt, idx) => {
        const letter = String.fromCharCode(65 + idx);
        html += `<button class="quiz-btn" onclick="checkTheaterQuiz(${idx})"><strong>${letter}.</strong> ${opt}</button>`;
      });
      optGrid.innerHTML = html;
    }

    function checkTheaterQuiz(selectedIdx) {
      const node = NODES.find(n => n.id === currentNodeId);
      if (!node) return;

      const optBtns = document.querySelectorAll('.quiz-btn');
      const fbBox = document.getElementById('theater-quiz-feedback');
      optBtns.forEach(b => b.disabled = true);

      if (selectedIdx === node.answer) {
        optBtns[selectedIdx].classList.add('correct');
        score += 50;
        document.getElementById('hud-score').textContent = `${score} pts`;
        fbBox.style.display = 'block';
        fbBox.style.background = 'rgba(16, 185, 129, 0.15)';
        fbBox.style.color = '#34d399';
        fbBox.innerHTML = `<strong>★ 回答正确！(+50星火)</strong> ${node.explanation}`;
        showToast('答题正确！');
      } else {
        optBtns[selectedIdx].classList.add('wrong');
        optBtns[node.answer].classList.add('correct');
        fbBox.style.display = 'block';
        fbBox.style.background = 'rgba(239, 68, 68, 0.15)';
        fbBox.style.color = '#f87171';
        fbBox.innerHTML = `<strong>⚠️ 答错提示：</strong> 正确为 ${String.fromCharCode(65 + node.answer)}。<br>${node.explanation}`;
      }
    }

    function speakTheaterQuote() {
      const node = NODES.find(n => n.id === currentNodeId);
      if (node && 'speechSynthesis' in window) {
        window.speechSynthesis.cancel();
        const ut = new SpeechSynthesisUtterance(node.hero_first_person_quote);
        ut.lang = 'zh-CN';
        window.speechSynthesis.speak(ut);
        showToast(`正在播放: ${node.hero_name} 口述`);
      }
    }

    function zoomTheaterScene() {
      const node = NODES.find(n => n.id === currentNodeId);
      if (!node) return;
      openLightbox(DIORAMA_DATA[node.scene_img_key] || DIORAMA_DATA['humen']);
    }

    function zoomTheaterHero() {
      const node = NODES.find(n => n.id === currentNodeId);
      if (!node) return;
      const hero = HERO_DIORAMA_DATA[node.hero_img_key] || HERO_DIORAMA_DATA['mao_1928_1935'];
      openLightbox(hero.b64);
    }

    function openLightbox(src) {
      document.getElementById('lightbox-img').src = src;
      document.getElementById('image-lightbox-modal').classList.add('active');
    }

    function closeLightbox() {
      document.getElementById('image-lightbox-modal').classList.remove('active');
    }

    function switchAct(actNum) {
      currentAct = actNum;
      [1, 2, 3].forEach(a => {
        const btn = document.getElementById(`act-btn-${a}`);
        if (btn) btn.classList.toggle('active', a === actNum);
      });
      const target = NODES.find(n => n.act === actNum);
      if (target) {
        showToast(`已切换至第 ${actNum} 幕战略战区`);
      }
    }

    function openCompendium(tab) {
      document.getElementById('compendium-drawer').classList.add('active');
      switchCompendiumTab(tab);
    }

    function closeCompendium() {
      document.getElementById('compendium-drawer').classList.remove('active');
    }

    function closeCompendiumOnBackdrop(e) {
      if (e.target.id === 'compendium-drawer') closeCompendium();
    }

    function switchCompendiumTab(tab) {
      ['meetings', 'works', 'land'].forEach(t => {
        const btn = document.getElementById(`tab-btn-${t}`);
        if (btn) btn.classList.toggle('active', t === tab);
      });
      const body = document.getElementById('compendium-tab-body');
      if (DRAWER_DATA[tab]) body.innerHTML = DRAWER_DATA[tab];
    }

    function showToast(msg) {
      const t = document.getElementById('app-toast');
      t.textContent = msg;
      t.style.display = 'block';
      setTimeout(() => t.style.display = 'none', 2400);
    }

    window.addEventListener('DOMContentLoaded', () => {
      initMapPanZoom();
      renderMapElements();
      showToast('欢迎进入方案C：全屏沉浸历史剧场沙盘！');
    });
  </script>
</body>
</html>
"""

html_c = html_c.replace('MAP_BG_PLACEHOLDER', map_bg_b64)
html_c = html_c.replace('SCENES_DIORAMA_PLACEHOLDER', json.dumps(scenes_diorama_dict, ensure_ascii=False))
html_c = html_c.replace('HERO_DIORAMA_PLACEHOLDER', json.dumps(hero_diorama_dict, ensure_ascii=False))
html_c = html_c.replace('NODES_DATA_PLACEHOLDER', json.dumps(nodes_data, ensure_ascii=False))
html_c = html_c.replace('DRAWER_DATA_PLACEHOLDER', json.dumps(drawer_data, ensure_ascii=False))

with open('史纲沙盘_方案C_全屏沉浸剧场.html', 'w', encoding='utf-8') as f:
    f.write(html_c)

print("Generated 史纲沙盘_方案C_全屏沉浸剧场.html successfully!")
