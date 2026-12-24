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

html_a = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>【方案A·战役双视窗微缩展台】考研史纲全景时空沙盘</title>
  <style>
    :root {
      --bg-dark: #07090e;
      --bg-surface: #0e121b;
      --bg-card: rgba(14, 20, 32, 0.94);
      --border-tactical: rgba(212, 175, 55, 0.35);
      --border-subtle: rgba(255, 255, 255, 0.12);
      --red-tactical: #d32f2f;
      --red-glow: rgba(211, 47, 47, 0.6);
      --gold-tactical: #d4af37;
      --gold-bright: #ffd700;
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

    /* 极简悬浮战术 HUD (开局纯净，高度仅 44px) */
    #hud-topbar {
      position: absolute;
      top: 14px;
      left: 20px;
      right: 20px;
      height: 46px;
      z-index: 100;
      display: flex;
      align-items: center;
      justify-content: space-between;
      pointer-events: none;
    }

    .hud-left-pill, .hud-center-pill, .hud-right-pill {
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

    .hud-title-badge {
      display: flex;
      align-items: center;
      gap: 8px;
    }

    .hud-star {
      color: var(--gold-bright);
      font-size: 14px;
      text-shadow: 0 0 8px var(--gold-glow);
    }

    .hud-main-title {
      font-family: var(--font-headline);
      font-size: 14px;
      font-weight: 700;
      letter-spacing: 1px;
      background: linear-gradient(90deg, #fff, var(--gold-bright));
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
    }

    /* 三幕切换胶囊 */
    .act-btn-pill {
      background: transparent;
      border: none;
      color: var(--text-sub);
      font-size: 11px;
      padding: 4px 10px;
      border-radius: 14px;
      cursor: pointer;
      transition: all 0.2s ease;
    }

    .act-btn-pill:hover {
      color: #fff;
      background: rgba(255, 255, 255, 0.08);
    }

    .act-btn-pill.active {
      background: linear-gradient(135deg, var(--gold-bright), #b8860b);
      color: #111;
      font-weight: 700;
      box-shadow: 0 0 10px var(--gold-glow);
    }

    .hud-action-btn {
      background: rgba(255, 255, 255, 0.06);
      border: 1px solid var(--border-subtle);
      color: var(--text-sub);
      font-size: 11px;
      padding: 3px 9px;
      border-radius: 12px;
      cursor: pointer;
      display: flex;
      align-items: center;
      gap: 4px;
      transition: all 0.2s ease;
    }

    .hud-action-btn:hover {
      background: rgba(212, 175, 55, 0.2);
      border-color: var(--gold-bright);
      color: var(--gold-bright);
    }

    /* 地图视口 (100% 占满，视野极其辽阔) */
    #map-viewport {
      position: absolute;
      top: 0;
      left: 0;
      width: 100%;
      height: 100%;
      overflow: hidden;
      cursor: grab;
      background: #0b0e14;
    }

    #map-viewport.grabbing {
      cursor: grabbing;
    }

    #sandtable-svg {
      width: 100%;
      height: 100%;
      transform-origin: 0 0;
      transition: transform 0.05s ease-out;
    }

    /* 优雅的战术推演虚线 (告别粗笨实线) */
    .campaign-route-line {
      fill: none;
      stroke-linecap: round;
      stroke-linejoin: round;
    }

    /* 精致微型兵棋旗帜 (彻底消除大黑块与丑陋黑圈) */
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

    .tactical-flag-pin.active .pin-inner {
      transform: scale(1.3);
    }

    /* 金色脉冲微光环 (替代丑陋黑圈) */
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

    /* 方案 A 核心：悬浮双 3D 视窗微缩展台 (#floating-diorama-card) */
    #floating-diorama-card {
      position: absolute;
      top: 76px;
      left: 50%;
      transform: translateX(-50%) translateY(20px);
      width: 680px;
      max-width: 94vw;
      background: var(--bg-card);
      border: 1.5px solid var(--border-tactical);
      border-radius: 12px;
      box-shadow: 0 20px 50px rgba(0, 0, 0, 0.88), 0 0 24px rgba(212, 175, 55, 0.2);
      backdrop-filter: blur(16px);
      z-index: 120;
      display: none;
      flex-direction: column;
      overflow: hidden;
      opacity: 0;
      transition: opacity 0.3s ease, transform 0.3s cubic-bezier(0.16, 1, 0.3, 1);
    }

    #floating-diorama-card.active {
      display: flex;
      opacity: 1;
      transform: translateX(-50%) translateY(0);
    }

    .diorama-card-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 10px 16px;
      background: rgba(0, 0, 0, 0.45);
      border-bottom: 1px solid var(--border-tactical);
    }

    .diorama-seq-badge {
      background: var(--red-tactical);
      color: #fff;
      font-size: 11px;
      font-weight: 700;
      padding: 2px 7px;
      border-radius: 4px;
    }

    .diorama-node-title {
      font-family: var(--font-headline);
      font-size: 1.15rem;
      color: var(--gold-bright);
      font-weight: 700;
      margin-left: 8px;
    }

    .diorama-card-close {
      background: transparent;
      border: none;
      color: var(--text-sub);
      font-size: 20px;
      cursor: pointer;
      width: 28px;
      height: 28px;
      display: flex;
      align-items: center;
      justify-content: center;
      border-radius: 50%;
    }

    .diorama-card-close:hover {
      background: rgba(255, 255, 255, 0.1);
      color: #fff;
    }

    /* 双 3D 展位微缩陈列 */
    .diorama-dual-stage {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 12px;
      padding: 12px;
      background: rgba(5, 7, 12, 0.6);
    }

    .stage-box {
      position: relative;
      border-radius: 8px;
      overflow: hidden;
      border: 1px solid var(--border-subtle);
      background: #000;
      height: 185px;
      display: flex;
      flex-direction: column;
      box-shadow: inset 0 0 16px rgba(0, 0, 0, 0.9);
      cursor: zoom-in;
    }

    .stage-box img {
      width: 100%;
      height: 100%;
      object-fit: cover;
      transition: transform 0.4s ease;
    }

    .stage-box:hover img {
      transform: scale(1.04);
    }

    .stage-tag {
      position: absolute;
      top: 8px;
      left: 8px;
      background: rgba(0, 0, 0, 0.8);
      border: 1px solid var(--border-tactical);
      color: var(--gold-bright);
      font-size: 10px;
      padding: 2px 8px;
      border-radius: 4px;
      z-index: 2;
    }

    .stage-overlay-caption {
      position: absolute;
      bottom: 0;
      left: 0;
      width: 100%;
      background: linear-gradient(0deg, rgba(0, 0, 0, 0.9) 0%, rgba(0, 0, 0, 0.3) 70%, transparent 100%);
      padding: 8px 10px 6px 10px;
      font-size: 11px;
      color: var(--text-main);
      z-index: 2;
    }

    /* 主角第一人称口述气泡 */
    .hero-speech-ribbon {
      background: rgba(212, 175, 55, 0.08);
      border-top: 1px solid var(--border-tactical);
      border-bottom: 1px solid var(--border-tactical);
      padding: 10px 16px;
      display: flex;
      align-items: flex-start;
      gap: 12px;
    }

    .hero-avatar-mini {
      width: 44px;
      height: 44px;
      border-radius: 50%;
      border: 1.5px solid var(--gold-bright);
      overflow: hidden;
      flex-shrink: 0;
      box-shadow: 0 0 8px var(--gold-glow);
      cursor: zoom-in;
    }

    .hero-avatar-mini img {
      width: 100%;
      height: 100%;
      object-fit: cover;
    }

    .hero-speech-content {
      flex: 1;
    }

    .hero-speech-name-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin-bottom: 3px;
    }

    .hero-speech-name {
      font-size: 12px;
      font-weight: 700;
      color: var(--gold-bright);
    }

    .speech-audio-btn {
      background: rgba(255, 215, 0, 0.15);
      border: 1px solid var(--gold-bright);
      color: var(--gold-bright);
      font-size: 10px;
      padding: 2px 8px;
      border-radius: 12px;
      cursor: pointer;
      display: flex;
      align-items: center;
      gap: 4px;
    }

    .speech-audio-btn:hover {
      background: var(--gold-bright);
      color: #000;
    }

    .hero-speech-quote {
      font-size: 12px;
      color: #f3f4f6;
      line-height: 1.5;
      font-style: italic;
      font-family: var(--font-headline);
    }

    /* 闯关选择题 */
    .diorama-body-panel {
      padding: 12px 16px;
      max-height: 240px;
      overflow-y: auto;
    }

    .quiz-title {
      font-size: 12px;
      font-weight: 700;
      color: var(--text-main);
      margin-bottom: 8px;
    }

    .quiz-options {
      display: flex;
      flex-direction: column;
      gap: 6px;
    }

    .quiz-option-btn {
      background: rgba(255, 255, 255, 0.04);
      border: 1px solid var(--border-subtle);
      border-radius: 6px;
      padding: 7px 10px;
      text-align: left;
      color: var(--text-sub);
      font-size: 12px;
      cursor: pointer;
      transition: all 0.2s;
    }

    .quiz-option-btn:hover {
      background: rgba(255, 255, 255, 0.08);
      color: #fff;
    }

    .quiz-option-btn.correct {
      background: rgba(16, 185, 129, 0.2) !important;
      border-color: #10b981 !important;
      color: #34d399 !important;
      font-weight: 700;
    }

    .quiz-option-btn.wrong {
      background: rgba(239, 68, 68, 0.2) !important;
      border-color: #ef4444 !important;
      color: #f87171 !important;
    }

    .quiz-feedback-box {
      margin-top: 8px;
      font-size: 11px;
      line-height: 1.4;
      display: none;
      padding: 6px 10px;
      border-radius: 4px;
    }

    .diorama-footer-actions {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 10px 16px;
      background: rgba(0, 0, 0, 0.5);
      border-top: 1px solid var(--border-tactical);
    }

    .open-dossier-btn {
      background: linear-gradient(135deg, var(--red-tactical), #991b1b);
      border: 1px solid var(--gold-bright);
      color: #fff;
      font-size: 12px;
      font-weight: 700;
      padding: 6px 14px;
      border-radius: 6px;
      cursor: pointer;
      box-shadow: 0 0 10px var(--red-glow);
    }

    /* 右侧深度案卷抽屉 (#dossier-card) */
    #dossier-card {
      position: absolute;
      top: 0;
      right: 0;
      width: 480px;
      max-width: 90vw;
      height: 100%;
      background: var(--bg-card);
      border-left: 2px solid var(--border-tactical);
      box-shadow: -8px 0 36px rgba(0, 0, 0, 0.9);
      backdrop-filter: blur(20px);
      z-index: 150;
      transform: translateX(100%);
      transition: transform 0.35s cubic-bezier(0.16, 1, 0.3, 1);
      display: flex;
      flex-direction: column;
    }

    #dossier-card.active {
      transform: translateX(0);
    }

    .dossier-header {
      padding: 14px 20px;
      background: rgba(0, 0, 0, 0.6);
      border-bottom: 1px solid var(--border-tactical);
      display: flex;
      align-items: center;
      justify-content: space-between;
    }

    .dossier-title {
      font-family: var(--font-headline);
      font-size: 1.2rem;
      color: var(--gold-bright);
      font-weight: 700;
    }

    .dossier-close {
      background: transparent;
      border: none;
      color: var(--text-sub);
      font-size: 24px;
      cursor: pointer;
    }

    .dossier-body {
      flex: 1;
      overflow-y: auto;
      padding: 16px 20px;
      display: flex;
      flex-direction: column;
      gap: 14px;
    }

    .dossier-hero-display {
      background: rgba(0, 0, 0, 0.4);
      border: 1px solid var(--border-tactical);
      border-radius: 8px;
      overflow: hidden;
    }

    .dossier-hero-img-wrap {
      width: 100%;
      height: 200px;
      background: #000;
      cursor: zoom-in;
    }

    .dossier-hero-img-wrap img {
      width: 100%;
      height: 100%;
      object-fit: cover;
    }

    .dossier-hero-meta-strip {
      padding: 8px 12px;
      background: rgba(14, 22, 34, 0.95);
      display: flex;
      align-items: center;
      justify-content: space-between;
    }

    .dossier-section {
      background: rgba(0, 0, 0, 0.25);
      border: 1px solid var(--border-subtle);
      border-radius: 8px;
      padding: 12px 14px;
    }

    .dossier-section-title {
      font-size: 13px;
      font-weight: 700;
      color: var(--gold-bright);
      margin-bottom: 6px;
      border-bottom: 1px solid rgba(212, 175, 55, 0.2);
      padding-bottom: 4px;
    }

    .dossier-text {
      font-size: 13px;
      line-height: 1.6;
      color: #e5e7eb;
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

    .lightbox-title {
      margin-top: 14px;
      font-family: var(--font-headline);
      font-size: 1.1rem;
      color: var(--gold-bright);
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

  <!-- 顶部轻量 HUD (44px, 开局纯净) -->
  <div id="hud-topbar">
    <div class="hud-left-pill">
      <div class="hud-title-badge">
        <span class="hud-star">★</span>
        <span class="hud-main-title">史纲全景时空沙盘 · 方案A</span>
      </div>
    </div>

    <!-- 三幕切换药丸 -->
    <div class="hud-center-pill">
      <button class="act-btn-pill active" id="act-btn-1" onclick="switchAct(1)">Ⅰ 寻路篇 (01-06)</button>
      <button class="act-btn-pill" id="act-btn-2" onclick="switchAct(2)">Ⅱ 破局篇 (07-21)</button>
      <button class="act-btn-pill" id="act-btn-3" onclick="switchAct(3)">Ⅲ 开新篇 (22-25)</button>
    </div>

    <div class="hud-right-pill">
      <button class="hud-action-btn" onclick="openCompendium('meetings')">🏛️ 会议库</button>
      <button class="hud-action-btn" onclick="openCompendium('works')">📚 著作库</button>
      <button class="hud-action-btn" onclick="openCompendium('land')">🌾 土地库</button>
      <button class="hud-action-btn" onclick="resetMapView()">🔄 视野复位</button>
      <span style="font-family:monospace; color:var(--gold-bright); font-size:11px;" id="hud-score">0 pts</span>
    </div>
  </div>

  <!-- 地图主视口 -->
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

      <!-- 底图 -->
      <image href="MAP_BG_PLACEHOLDER" width="1376" height="768" filter="url(#parchment-filter)" />

      <!-- 优雅的推演路线 (金色与朱红细光轨) -->
      <g id="campaign-routes-layer"></g>

      <!-- 25 个微型精致兵棋旗标 (彻底消除大黑块与丑陋黑圈) -->
      <g id="campaign-pins-layer"></g>
    </svg>
  </div>

  <!-- 悬浮双 3D 视窗微缩展台 (#floating-diorama-card) -->
  <div id="floating-diorama-card">
    <div class="diorama-card-header">
      <div>
        <span class="diorama-seq-badge" id="float-card-seq">据点 01 / 25</span>
        <span class="diorama-node-title" id="float-card-title">虎门销烟与鸦片战争</span>
      </div>
      <button class="diorama-card-close" onclick="closeFloatingDiorama()">✕</button>
    </div>

    <!-- 双 3D 展位微缩陈列：左战场沙盘，右时代主角雕像 -->
    <div class="diorama-dual-stage">
      <div class="stage-box" onclick="zoomDioramaScene()">
        <span class="stage-tag">★ 3D 微缩战役沙盘</span>
        <img id="float-scene-img" src="" alt="战役沙盘">
        <div class="stage-overlay-caption" id="float-scene-caption">战役地形沙盘</div>
      </div>
      <div class="stage-box" onclick="zoomHeroPortrait()">
        <span class="stage-tag" style="border-color:#ffd700; color:#ffd700;">👤 时代主角 3D 肖像微缩雕塑</span>
        <img id="float-hero-img" src="" alt="主角雕像">
        <div class="stage-overlay-caption" id="float-hero-caption">时代装束肖像</div>
      </div>
    </div>

    <!-- 主角第一人称口述气泡 -->
    <div class="hero-speech-ribbon">
      <div class="hero-avatar-mini" onclick="zoomHeroPortrait()">
        <img id="float-avatar-mini" src="" alt="主角头像">
      </div>
      <div class="hero-speech-content">
        <div class="hero-speech-name-row">
          <span class="hero-speech-name" id="float-hero-name">林则徐</span>
          <button class="speech-audio-btn" onclick="speakCurrentQuote()">
            <span>🔊</span>
            <span>聆听主角口述</span>
          </button>
        </div>
        <p class="hero-speech-quote" id="float-hero-quote">“若鸦片一日未绝，本大臣一日不回！”</p>
      </div>
    </div>

    <!-- 考研真题即时闯关 -->
    <div class="diorama-body-panel">
      <div class="quiz-title">
        <span>⚔️ 考研实战真题检验:</span>
        <span id="quiz-question-text">近代中国半殖民地半封建社会的最主要矛盾是？</span>
      </div>
      <div class="quiz-options" id="quiz-options-container"></div>
      <div class="quiz-feedback-box" id="quiz-feedback-box"></div>
    </div>

    <!-- 底部操作条 -->
    <div class="diorama-footer-actions">
      <span style="font-size:11px; color:var(--text-sub);" id="float-gold-tip">💡 核心考点提要</span>
      <button class="open-dossier-btn" onclick="openDossierDrawer()">
        <span>📑 调取绝密案卷与深度解析</span>
        <span>→</span>
      </button>
    </div>
  </div>

  <!-- 右侧深度案卷抽屉 (#dossier-card) -->
  <aside id="dossier-card">
    <div class="dossier-header">
      <div>
        <div style="font-size:11px; color:var(--gold-bright);" id="dossier-seq-label">DOSSIER 01 / 25</div>
        <h2 class="dossier-title" id="dossier-title">战役名称</h2>
      </div>
      <button class="dossier-close" onclick="closeDossierDrawer()">✕</button>
    </div>

    <div class="dossier-body">
      <!-- 时代主角 3D 肖像微缩展板 -->
      <div class="dossier-hero-display">
        <div class="dossier-hero-img-wrap" onclick="zoomHeroPortrait()">
          <img id="dossier-hero-img" src="" alt="主角 3D 雕塑">
        </div>
        <div class="dossier-hero-meta-strip">
          <span style="font-size:12px; font-weight:700; color:var(--gold-bright);" id="dossier-hero-name">主角名称</span>
          <span style="font-size:11px; color:var(--text-sub);" id="dossier-hero-costume">时代装束</span>
        </div>
      </div>

      <div class="dossier-section">
        <div class="dossier-section-title">🎙️ 历史主角亲历口述</div>
        <p class="dossier-text" id="dossier-hero-speech" style="font-style:italic; font-family:var(--font-headline);"></p>
      </div>

      <div class="dossier-section">
        <div class="dossier-section-title">⚠️ 【时代危局】历史背景</div>
        <p class="dossier-text" id="dossier-crisis-text"></p>
      </div>

      <div class="dossier-section">
        <div class="dossier-section-title">⚡ 【历史抉择】领袖决断</div>
        <p class="dossier-text" id="dossier-decision-text"></p>
      </div>

      <div class="dossier-section">
        <div class="dossier-section-title">🔄 【成败因果】深层推演</div>
        <p class="dossier-text" id="dossier-result-text"></p>
      </div>

      <div class="dossier-section" style="border-color: rgba(239, 68, 68, 0.4); background: rgba(239, 68, 68, 0.05);">
        <div class="dossier-section-title" style="color:#f87171;">🚨 【考研命题高频陷阱预警】</div>
        <p class="dossier-text" id="dossier-traps-text" style="color:#fca5a5;"></p>
      </div>

      <div class="dossier-section" style="border-color: rgba(255, 215, 0, 0.4); background: rgba(255, 215, 0, 0.05);">
        <div class="dossier-section-title" style="color:var(--gold-bright);">🏆 官方大题提分金句背诵</div>
        <p class="dossier-text" id="dossier-gold-text" style="font-weight:700; color:#fef08a;"></p>
      </div>
    </div>
  </aside>

  <!-- 专题模态框 -->
  <div id="compendium-drawer" onclick="closeCompendiumOnBackdrop(event)">
    <div class="compendium-modal-box">
      <div class="compendium-modal-header">
        <h3 style="font-family:var(--font-headline); font-size:1.2rem; color:var(--gold-bright);">★ 考研史纲核心专题知识总库</h3>
        <button class="diorama-card-close" onclick="closeCompendium()">✕</button>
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
    <div class="lightbox-title" id="lightbox-title">3D 微缩模型超清鉴赏</div>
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
        if (e.target.closest('.tactical-flag-pin') || e.target.closest('#floating-diorama-card')) return;
        isDragging = true;
        viewport.classList.add('grabbing');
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
        viewport.classList.remove('grabbing');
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

      // 路线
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

      // 旗标：小巧精致立体金属兵旗 (无大黑框，带细楷文字)
      let pinsHtml = '';
      NODES.forEach((node, index) => {
        const isCurrent = node.id === currentNodeId;
        const seq = String(index + 1).padStart(2, '0');
        const flagColor = node.act === 1 ? '#d4af37' : (node.act === 2 ? '#d32f2f' : '#2563eb');

        pinsHtml += `
          <g class="tactical-flag-pin ${isCurrent ? 'active' : ''}" 
             id="pin-${node.id}" 
             transform="translate(${node.x}, ${node.y})"
             onclick="selectNode('${node.id}')">
            
            <!-- 金色柔光微波环 (绝无黑圈) -->
            <circle cx="0" cy="0" r="8" fill="none" stroke="${flagColor}" class="pin-pulse-gold" />
            
            <g class="pin-inner">
              <!-- 精巧金属旗杆 -->
              <line x1="0" y1="0" x2="0" y2="-22" stroke="#f3f4f6" stroke-width="1.8" stroke-linecap="round" />
              
              <!-- 战术兵旗 -->
              <path d="M 0 -22 L 18 -17 L 0 -11 Z" fill="${flagColor}" stroke="#ffd700" stroke-width="1" />
              <text x="5" y="-15" font-size="7" font-weight="bold" fill="#ffffff" font-family="monospace">${seq}</text>
              
              <!-- 轻盈微型细字地名 (无背景大黑框，通透开阔) -->
              <text x="0" y="12" class="pin-text-label" text-anchor="middle">
                ${node.year} ${node.title.slice(0, 4)}
              </text>
            </g>
          </g>
        `;
      });
      pinsLayer.innerHTML = pinsHtml;
    }

    function selectNode(nodeId) {
      const node = NODES.find(n => n.id === nodeId);
      if (!node) return;

      currentNodeId = nodeId;
      unlockedNodes.add(nodeId);
      currentAct = node.act;

      [1, 2, 3].forEach(act => {
        const btn = document.getElementById(`act-btn-${act}`);
        if (btn) {
          if (act === currentAct) btn.classList.add('active');
          else btn.classList.remove('active');
        }
      });

      document.querySelectorAll('.tactical-flag-pin').forEach(pin => pin.classList.remove('active'));
      const activePin = document.getElementById(`pin-${nodeId}`);
      if (activePin) activePin.classList.add('active');

      const sceneB64 = DIORAMA_DATA[node.scene_img_key] || DIORAMA_DATA['humen'];
      const heroData = HERO_DIORAMA_DATA[node.hero_img_key] || HERO_DIORAMA_DATA['mao_1928_1935'];
      const nodeIdx = NODES.findIndex(n => n.id === nodeId);

      // 填充悬浮展台
      document.getElementById('float-card-seq').textContent = `据点 ${String(nodeIdx + 1).padStart(2, '0')} / 25 · 第 ${node.act} 幕`;
      document.getElementById('float-card-title').textContent = `${node.year} · ${node.title}`;
      
      document.getElementById('float-scene-img').src = sceneB64;
      document.getElementById('float-scene-caption').textContent = `3D沙盘: ${node.location}`;

      document.getElementById('float-hero-img').src = heroData.b64;
      document.getElementById('float-hero-caption').textContent = `${heroData.title}`;

      document.getElementById('float-avatar-mini').src = heroData.b64;
      document.getElementById('float-hero-name').textContent = `${node.hero_name}`;
      document.getElementById('float-hero-quote').textContent = `“${node.hero_first_person_quote}”`;
      document.getElementById('float-gold-tip').textContent = `💡 ${node.gold_quote.slice(0, 30)}...`;

      renderQuiz(node);

      // 显示展台
      document.getElementById('floating-diorama-card').classList.add('active');

      // 同步案卷抽屉内容
      syncDossierContent(node, heroData);
    }

    function renderQuiz(node) {
      const qText = document.getElementById('quiz-question-text');
      const optContainer = document.getElementById('quiz-options-container');
      const feedbackBox = document.getElementById('quiz-feedback-box');

      qText.textContent = node.question;
      feedbackBox.style.display = 'none';

      let html = '';
      node.options.forEach((opt, idx) => {
        const letter = String.fromCharCode(65 + idx);
        html += `<button class="quiz-option-btn" onclick="checkQuizAnswer(${idx})"><strong>${letter}.</strong> ${opt}</button>`;
      });
      optContainer.innerHTML = html;
    }

    function checkQuizAnswer(selectedIdx) {
      const node = NODES.find(n => n.id === currentNodeId);
      if (!node) return;

      const optBtns = document.querySelectorAll('.quiz-option-btn');
      const feedbackBox = document.getElementById('quiz-feedback-box');
      optBtns.forEach(b => b.disabled = true);

      if (selectedIdx === node.answer) {
        optBtns[selectedIdx].classList.add('correct');
        score += 50;
        document.getElementById('hud-score').textContent = `${score} pts`;
        feedbackBox.style.display = 'block';
        feedbackBox.style.background = 'rgba(16, 185, 129, 0.15)';
        feedbackBox.style.color = '#34d399';
        feedbackBox.innerHTML = `<strong>★ 回答正确！(+50星火)</strong> ${node.explanation}`;
        showToast('答题正确！');
      } else {
        optBtns[selectedIdx].classList.add('wrong');
        optBtns[node.answer].classList.add('correct');
        feedbackBox.style.display = 'block';
        feedbackBox.style.background = 'rgba(239, 68, 68, 0.15)';
        feedbackBox.style.color = '#f87171';
        feedbackBox.innerHTML = `<strong>⚠️ 答错提示：</strong> 正确为 ${String.fromCharCode(65 + node.answer)}。<br>${node.explanation}`;
      }
    }

    function syncDossierContent(node, heroData) {
      const nodeIdx = NODES.findIndex(n => n.id === node.id);
      document.getElementById('dossier-seq-label').textContent = `DOSSIER 绝密案卷 ${String(nodeIdx + 1).padStart(2, '0')} / 25`;
      document.getElementById('dossier-title').textContent = `${node.year} · ${node.title}`;
      
      document.getElementById('dossier-hero-img').src = heroData.b64;
      document.getElementById('dossier-hero-name').textContent = heroData.title;
      document.getElementById('dossier-hero-costume').textContent = heroData.desc;

      document.getElementById('dossier-hero-speech').textContent = `“${node.hero_first_person_quote}”`;
      document.getElementById('dossier-crisis-text').textContent = node.cause_crisis;
      document.getElementById('dossier-decision-text').textContent = node.cause_decision;
      document.getElementById('dossier-result-text').textContent = node.cause_result;
      document.getElementById('dossier-traps-text').textContent = node.exam_traps;
      document.getElementById('dossier-gold-text').textContent = node.gold_quote;
    }

    function openDossierDrawer() {
      closeFloatingDiorama();
      document.getElementById('dossier-card').classList.add('active');
    }

    function closeDossierDrawer() {
      document.getElementById('dossier-card').classList.remove('active');
    }

    function closeFloatingDiorama() {
      document.getElementById('floating-diorama-card').classList.remove('active');
    }

    function switchAct(actNum) {
      currentAct = actNum;
      const target = NODES.find(n => n.act === actNum);
      if (target) selectNode(target.id);
    }

    function speakCurrentQuote() {
      const node = NODES.find(n => n.id === currentNodeId);
      if (node && 'speechSynthesis' in window) {
        window.speechSynthesis.cancel();
        const ut = new SpeechSynthesisUtterance(node.hero_first_person_quote);
        ut.lang = 'zh-CN';
        window.speechSynthesis.speak(ut);
        showToast(`正在播放: ${node.hero_name} 口述`);
      }
    }

    function zoomDioramaScene() {
      const node = NODES.find(n => n.id === currentNodeId);
      if (!node) return;
      openLightbox(DIORAMA_DATA[node.scene_img_key] || DIORAMA_DATA['humen'], `3D微缩战役沙盘 · ${node.title}`);
    }

    function zoomHeroPortrait() {
      const node = NODES.find(n => n.id === currentNodeId);
      if (!node) return;
      const hero = HERO_DIORAMA_DATA[node.hero_img_key] || HERO_DIORAMA_DATA['mao_1928_1935'];
      openLightbox(hero.b64, `时代主角 3D 肖像微缩雕塑 · ${hero.title}`);
    }

    function openLightbox(src, title) {
      document.getElementById('lightbox-img').src = src;
      document.getElementById('lightbox-title').textContent = title;
      document.getElementById('image-lightbox-modal').classList.add('active');
    }

    function closeLightbox() {
      document.getElementById('image-lightbox-modal').classList.remove('active');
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
      // 开局纯净大地图：选定首个节点但保持收起，让用户一进门就是辽阔大沙盘！
      const first = NODES[0];
      syncDossierContent(first, HERO_DIORAMA_DATA[first.hero_img_key]);
      showToast('欢迎进入方案A：战役沙盘大地图！');
    });
  </script>
</body>
</html>
"""

html_a = html_a.replace('MAP_BG_PLACEHOLDER', map_bg_b64)
html_a = html_a.replace('SCENES_DIORAMA_PLACEHOLDER', json.dumps(scenes_diorama_dict, ensure_ascii=False))
html_a = html_a.replace('HERO_DIORAMA_PLACEHOLDER', json.dumps(hero_diorama_dict, ensure_ascii=False))
html_a = html_a.replace('NODES_DATA_PLACEHOLDER', json.dumps(nodes_data, ensure_ascii=False))
html_a = html_a.replace('DRAWER_DATA_PLACEHOLDER', json.dumps(drawer_data, ensure_ascii=False))

with open('史纲沙盘_方案A_战役双视窗.html', 'w', encoding='utf-8') as f:
    f.write(html_a)

print("Generated 史纲沙盘_方案A_战役双视窗.html successfully!")
