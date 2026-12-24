import json

print("Starting to assemble the Story Campaign Murder-Mystery Sandtable Edition...")

with open('extracted_map_bg_b64.txt', 'r', encoding='utf-8') as f:
    map_bg_b64 = f.read().strip()

with open('extracted_diorama_scenes.json', 'r', encoding='utf-8') as f:
    scenes_diorama_dict = json.load(f)

with open('hero_b64.json', 'r', encoding='utf-8') as f:
    hero_diorama_dict = json.load(f)

with open('nodes_v4_rich.json', 'r', encoding='utf-8') as f:
    nodes_data = json.load(f)

with open('extracted_drawer_data.json', 'r', encoding='utf-8') as f:
    drawer_data = json.load(f)

# Acoustic persona presets mapped to hero keys
acoustic_personas = {
    "linzexu_1840": {"pitch": 0.85, "rate": 0.95, "style": "深沉忠毅·钦差督抚声线"},
    "sun_1911": {"pitch": 0.96, "rate": 1.05, "style": "意气风发·辛亥革命领袖声线"},
    "sun_1924": {"pitch": 0.82, "rate": 0.88, "style": "银发沧桑·晚年刚毅博爱声线"},
    "mao_1921": {"pitch": 1.12, "rate": 1.05, "style": "风华正茂·青年学子铿锵声线"},
    "mao_1928_1935": {"pitch": 0.90, "rate": 0.95, "style": "沉稳深邃·红军转折破局声线"},
    "mao_1938_1945": {"pitch": 0.88, "rate": 0.90, "style": "气定神闲·延安窑洞持久战声线"},
    "mao_1949": {"pitch": 0.92, "rate": 0.85, "style": "庄严洪亮·开国大典宣告大国声线"},
    "deng_1978": {"pitch": 0.84, "rate": 0.95, "style": "实事求是·改革总设计师睿智声线"},
    "deng_1992": {"pitch": 0.78, "rate": 0.98, "style": "言简意赅·南方谈话果决长者声线"}
}

# Attach acoustic persona info to heroes in nodes_data
for n in nodes_data:
    for h in n.get('heroes', []):
        img_k = h.get('hero_img_key', '')
        if img_k in acoustic_personas:
            h['voice_config'] = acoustic_personas[img_k]
        else:
            h['voice_config'] = {"pitch": 0.9, "rate": 0.95, "style": "沉稳历史原声"}

html_template = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>《中国近现代史纲要》历史剧本杀时空沙盘 · 终极版</title>
  <style>
    :root {
      --bg-dark: #05070a;
      --bg-surface: #0a0e16;
      --bg-card: rgba(12, 17, 26, 0.96);
      --border-gold: rgba(212, 175, 55, 0.45);
      --border-subtle: rgba(255, 255, 255, 0.12);
      --gold-bright: #ffd700;
      --gold-tactical: #d4af37;
      --gold-glow: rgba(255, 215, 0, 0.5);
      --red-tactical: #d32f2f;
      --red-glow: rgba(211, 47, 47, 0.6);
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

    /* ========================================================
       【序幕大厅：剧本杀模式选择界面 (Game Mode Selection)】
       ======================================================== */
    #mode-selection-portal {
      position: fixed;
      top: 0;
      left: 0;
      width: 100%;
      height: 100%;
      background: radial-gradient(circle at 50% 35%, #151d2f 0%, #040609 85%);
      z-index: 500;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      transition: opacity 0.5s ease, transform 0.5s ease;
    }

    #mode-selection-portal.portal-closed {
      opacity: 0;
      transform: scale(1.05);
      pointer-events: none;
    }

    .portal-banner {
      text-align: center;
      margin-bottom: 36px;
    }

    .portal-emblem {
      width: 58px;
      height: 58px;
      border-radius: 50%;
      background: linear-gradient(135deg, var(--red-tactical), #800);
      border: 2px solid var(--gold-bright);
      box-shadow: 0 0 24px var(--red-glow);
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 26px;
      margin: 0 auto 16px auto;
      color: var(--gold-bright);
    }

    .portal-title {
      font-family: var(--font-headline);
      font-size: 2.2rem;
      font-weight: 700;
      letter-spacing: 3px;
      background: linear-gradient(90deg, #ffffff, var(--gold-bright), #e2b714);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
      margin-bottom: 8px;
    }

    .portal-subtitle {
      font-size: 13px;
      color: var(--text-sub);
      letter-spacing: 1.5px;
    }

    .modes-deck {
      display: flex;
      align-items: center;
      gap: 28px;
      max-width: 900px;
      width: 90vw;
    }

    .mode-card {
      flex: 1;
      background: rgba(14, 20, 32, 0.9);
      border: 2px solid var(--border-gold);
      border-radius: 16px;
      padding: 32px 24px;
      display: flex;
      flex-direction: column;
      align-items: center;
      text-align: center;
      cursor: pointer;
      box-shadow: 0 16px 40px rgba(0, 0, 0, 0.8), inset 0 0 30px rgba(0, 0, 0, 0.5);
      backdrop-filter: blur(16px);
      transition: all 0.3s cubic-bezier(0.16, 1, 0.3, 1);
      position: relative;
      overflow: hidden;
    }

    .mode-card:hover {
      transform: translateY(-8px) scale(1.02);
      border-color: var(--gold-bright);
      box-shadow: 0 24px 60px rgba(0, 0, 0, 0.9), 0 0 30px var(--gold-glow);
    }

    .mode-card.recommended::before {
      content: "★ 考研破局推荐";
      position: absolute;
      top: 12px;
      right: -30px;
      background: linear-gradient(135deg, var(--red-tactical), #b91c1c);
      color: #fff;
      font-size: 10px;
      font-weight: 700;
      padding: 3px 32px;
      transform: rotate(45deg);
      box-shadow: 0 2px 8px rgba(0, 0, 0, 0.6);
    }

    .mode-icon-circle {
      width: 64px;
      height: 64px;
      border-radius: 50%;
      background: rgba(255, 215, 0, 0.1);
      border: 1.5px solid var(--gold-tactical);
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 28px;
      margin-bottom: 18px;
      transition: transform 0.3s;
    }

    .mode-card:hover .mode-icon-circle {
      transform: scale(1.12);
      background: rgba(255, 215, 0, 0.2);
    }

    .mode-title {
      font-family: var(--font-headline);
      font-size: 1.35rem;
      font-weight: 700;
      color: var(--gold-bright);
      margin-bottom: 8px;
    }

    .mode-tagline {
      font-size: 11px;
      color: var(--red-tactical);
      background: rgba(211, 47, 47, 0.12);
      border: 1px solid rgba(211, 47, 47, 0.4);
      padding: 2px 8px;
      border-radius: 12px;
      margin-bottom: 14px;
      font-weight: 600;
    }

    .mode-desc {
      font-size: 12px;
      line-height: 1.6;
      color: #d1d5db;
      margin-bottom: 24px;
      flex: 1;
    }

    .mode-enter-btn {
      width: 100%;
      background: linear-gradient(135deg, var(--gold-bright), #b8860b);
      border: none;
      color: #111;
      font-size: 13px;
      font-weight: 700;
      padding: 10px 0;
      border-radius: 20px;
      letter-spacing: 1px;
      box-shadow: 0 4px 16px var(--gold-glow);
    }

    /* ========================================================
       【第一层：纯净战略大沙盘 (A方案一目了然)】
       ======================================================== */
    #map-stage-layer {
      position: absolute;
      top: 0;
      left: 0;
      width: 100%;
      height: 100%;
      transition: opacity 0.35s ease, transform 0.35s ease;
      z-index: 10;
    }

    #map-stage-layer.hidden-stage {
      opacity: 0;
      transform: scale(0.96);
      pointer-events: none;
    }

    /* 顶部悬浮战术 HUD */
    #hud-topbar {
      position: absolute;
      top: 14px;
      left: 20px;
      right: 20px;
      height: 46px;
      z-index: 25;
      display: flex;
      align-items: center;
      justify-content: space-between;
      pointer-events: none;
    }

    .hud-pill {
      pointer-events: auto;
      background: rgba(8, 12, 20, 0.88);
      border: 1px solid var(--border-gold);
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

    .mode-indicator-badge {
      font-size: 10px;
      background: var(--red-tactical);
      color: #fff;
      padding: 1px 7px;
      border-radius: 10px;
      font-weight: 700;
    }

    .act-pill-btn {
      background: transparent;
      border: none;
      color: var(--text-sub);
      font-size: 11px;
      padding: 4px 12px;
      border-radius: 14px;
      cursor: pointer;
      transition: all 0.2s ease;
      display: flex;
      align-items: center;
      gap: 5px;
    }

    .act-pill-btn:hover {
      color: #fff;
    }

    .act-pill-btn.active {
      background: linear-gradient(135deg, var(--gold-bright), #b8860b);
      color: #111;
      font-weight: 700;
      box-shadow: 0 0 10px var(--gold-glow);
    }

    .hud-btn {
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
    }

    .hud-btn:hover {
      background: rgba(212, 175, 55, 0.2);
      border-color: var(--gold-bright);
      color: var(--gold-bright);
    }

    #map-viewport {
      width: 100%;
      height: 100%;
      overflow: hidden;
      cursor: grab;
      background: #05070a;
    }

    #sandtable-svg {
      width: 100%;
      height: 100%;
      transform-origin: 0 0;
      transition: transform 0.45s cubic-bezier(0.2, 0.8, 0.2, 1);
    }

    .campaign-route-line {
      fill: none;
      stroke-linecap: round;
      stroke-linejoin: round;
      transition: opacity 0.3s ease;
    }

    /* 精致微型兵棋旗标 (彻底杜绝大黑框与黑圈) */
    .tactical-flag-pin {
      cursor: pointer;
      transition: opacity 0.3s ease;
    }

    .pin-inner {
      transform-origin: 0 0;
      transition: transform 0.25s cubic-bezier(0.34, 1.56, 0.64, 1);
    }

    .tactical-flag-pin:hover .pin-inner {
      transform: scale(1.25);
    }

    .tactical-flag-pin.active .pin-inner {
      transform: scale(1.35);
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

    /* 战争迷雾锁定据点 */
    .tactical-flag-pin.locked-fog {
      opacity: 0.22;
      filter: grayscale(1);
    }

    .tactical-flag-pin.locked-fog:hover .pin-inner {
      transform: none;
    }

    #hover-quick-card {
      position: absolute;
      z-index: 40;
      background: rgba(10, 14, 22, 0.94);
      border: 1px solid var(--border-gold);
      border-radius: 8px;
      padding: 6px 12px;
      font-size: 12px;
      color: #fef08a;
      backdrop-filter: blur(8px);
      box-shadow: 0 8px 24px rgba(0, 0, 0, 0.8);
      pointer-events: none;
      display: none;
      transform: translate(-50%, -120%);
    }

    /* ========================================================
       【第二层：全屏沉浸历史剧场 (C方案沉浸展厅 + 3D人物聚光灯舞台)】
       ======================================================== */
    #fullscreen-theater {
      position: absolute;
      top: 0;
      left: 0;
      width: 100%;
      height: 100%;
      background: radial-gradient(circle at 50% 20%, #111827 0%, #040609 100%);
      z-index: 50;
      display: none;
      flex-direction: column;
      opacity: 0;
      transition: opacity 0.35s ease;
      overflow: hidden;
    }

    #fullscreen-theater.active {
      display: flex;
      opacity: 1;
    }

    .theater-top-bar {
      height: 64px;
      padding: 0 28px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      border-bottom: 1px solid var(--border-gold);
      background: rgba(8, 12, 20, 0.94);
      backdrop-filter: blur(14px);
      box-shadow: 0 4px 24px rgba(0, 0, 0, 0.85);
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

    .theater-narrator-switch-box {
      display: flex;
      align-items: center;
      background: rgba(0, 0, 0, 0.65);
      border: 1px solid var(--border-gold);
      border-radius: 20px;
      padding: 3px;
      gap: 4px;
    }

    .narrator-tab-btn {
      background: transparent;
      border: none;
      color: var(--text-sub);
      font-size: 11px;
      padding: 5px 12px;
      border-radius: 16px;
      cursor: pointer;
      display: flex;
      align-items: center;
      gap: 6px;
      transition: all 0.2s;
    }

    .narrator-tab-btn:hover {
      color: #fff;
      background: rgba(255, 255, 255, 0.08);
    }

    .narrator-tab-btn.active {
      background: linear-gradient(135deg, var(--gold-bright), #b8860b);
      color: #111;
      font-weight: 700;
      box-shadow: 0 0 10px var(--gold-glow);
    }

    .theater-back-btn {
      background: linear-gradient(135deg, #2563eb, #1d4ed8);
      border: 1px solid rgba(255, 255, 255, 0.3);
      color: #fff;
      font-size: 12px;
      font-weight: 700;
      padding: 7px 18px;
      border-radius: 20px;
      cursor: pointer;
      display: flex;
      align-items: center;
      gap: 6px;
      box-shadow: 0 0 14px rgba(37, 99, 235, 0.5);
      transition: all 0.2s ease;
    }

    .theater-back-btn:hover {
      transform: scale(1.05);
      background: #3b82f6;
    }

    .theater-main-stage {
      flex: 1;
      display: grid;
      grid-template-columns: 50% 50%;
      overflow: hidden;
    }

    .theater-left-stage {
      padding: 20px 24px;
      display: flex;
      flex-direction: column;
      gap: 16px;
      overflow-y: auto;
      background: rgba(0, 0, 0, 0.35);
      border-right: 1px solid var(--border-gold);
    }

    .theater-scene-card {
      background: rgba(14, 20, 32, 0.9);
      border: 1.5px solid var(--border-gold);
      border-radius: 12px;
      overflow: hidden;
      box-shadow: 0 12px 32px rgba(0, 0, 0, 0.85);
      cursor: zoom-in;
    }

    .theater-scene-img-wrap {
      width: 100%;
      height: 230px;
      position: relative;
      background: #000;
    }

    .theater-scene-img-wrap img {
      width: 100%;
      height: 100%;
      object-fit: cover;
      transition: transform 0.4s ease;
    }

    .theater-scene-meta {
      padding: 8px 14px;
      background: rgba(10, 14, 22, 0.95);
      border-top: 1px solid var(--border-subtle);
      display: flex;
      align-items: center;
      justify-content: space-between;
    }

    /* 时代主角 3D 肖像微缩展台 (聚光灯微缩人物雕塑) */
    .theater-hero-stage-card {
      background: radial-gradient(circle at 50% 25%, rgba(212, 175, 55, 0.18) 0%, rgba(10, 14, 24, 0.96) 75%);
      border: 1.5px solid var(--gold-tactical);
      border-radius: 12px;
      overflow: hidden;
      position: relative;
      box-shadow: 0 16px 40px rgba(0, 0, 0, 0.9), inset 0 0 30px rgba(212, 175, 55, 0.12);
      display: flex;
      flex-direction: column;
    }

    .theater-hero-spotlight-area {
      width: 100%;
      height: 250px;
      position: relative;
      overflow: hidden;
      display: flex;
      align-items: center;
      justify-content: center;
      cursor: zoom-in;
    }

    .theater-hero-spotlight-area img {
      width: 100%;
      height: 100%;
      object-fit: cover;
      transition: transform 0.35s ease;
    }

    .hero-statue-pedestal-strip {
      padding: 10px 16px;
      background: rgba(8, 12, 18, 0.96);
      border-top: 1.5px solid var(--border-gold);
      display: flex;
      align-items: center;
      justify-content: space-between;
    }

    .hero-statue-name {
      font-size: 13px;
      font-weight: 700;
      color: var(--gold-bright);
      display: flex;
      align-items: center;
      gap: 6px;
    }

    .hero-statue-costume {
      font-size: 11px;
      color: var(--text-sub);
    }

    .theater-right-dossier {
      padding: 22px 28px;
      overflow-y: auto;
      display: flex;
      flex-direction: column;
      gap: 16px;
    }

    .theater-speech-banner {
      background: rgba(212, 175, 55, 0.09);
      border: 1.5px solid var(--border-gold);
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

    .speech-speaker-label {
      font-size: 13px;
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

    .theater-focus-tip {
      font-size: 12px;
      color: #cbd5e1;
      line-height: 1.5;
      background: rgba(0, 0, 0, 0.4);
      padding: 6px 12px;
      border-radius: 6px;
      border-left: 3px solid var(--gold-bright);
    }

    .theater-block {
      background: rgba(255, 255, 255, 0.03);
      border: 1px solid var(--border-subtle);
      border-radius: 8px;
      padding: 12px 16px;
    }

    .theater-block-head {
      font-size: 13px;
      font-weight: 700;
      color: var(--gold-bright);
      margin-bottom: 6px;
      border-bottom: 1px solid rgba(212, 175, 55, 0.2);
      padding-bottom: 4px;
    }

    .theater-block-text {
      font-size: 13px;
      line-height: 1.6;
      color: #e5e7eb;
    }

    .theater-quiz-block {
      background: rgba(14, 20, 32, 0.9);
      border: 1.5px solid var(--border-gold);
      border-radius: 10px;
      padding: 14px 18px;
    }

    .quiz-options-list {
      display: flex;
      flex-direction: column;
      gap: 6px;
      margin-top: 8px;
    }

    .quiz-opt-btn {
      background: rgba(255, 255, 255, 0.04);
      border: 1px solid var(--border-subtle);
      border-radius: 6px;
      padding: 7px 12px;
      text-align: left;
      color: var(--text-sub);
      font-size: 12px;
      cursor: pointer;
      transition: all 0.2s;
    }

    .quiz-opt-btn:hover {
      background: rgba(255, 255, 255, 0.08);
      color: #fff;
    }

    .quiz-opt-btn.correct {
      background: rgba(16, 185, 129, 0.2) !important;
      border-color: #10b981 !important;
      color: #34d399 !important;
      font-weight: 700;
    }

    .quiz-opt-btn.wrong {
      background: rgba(239, 68, 68, 0.2) !important;
      border-color: #ef4444 !important;
      color: #f87171 !important;
    }

    .quiz-result-box {
      margin-top: 8px;
      padding: 8px 12px;
      border-radius: 6px;
      font-size: 12px;
      line-height: 1.5;
      display: none;
    }

    /* 征程过关·军情飞报模态框 */
    #campaign-advance-modal {
      position: fixed;
      top: 0;
      left: 0;
      width: 100%;
      height: 100%;
      background: rgba(0, 0, 0, 0.85);
      z-index: 600;
      display: none;
      align-items: center;
      justify-content: center;
    }

    #campaign-advance-modal.active {
      display: flex;
    }

    .advance-box {
      width: 480px;
      max-width: 90vw;
      background: var(--bg-card);
      border: 2px solid var(--gold-bright);
      border-radius: 14px;
      padding: 24px;
      text-align: center;
      box-shadow: 0 0 50px var(--gold-glow);
    }

    .advance-badge {
      font-size: 44px;
      margin-bottom: 10px;
    }

    .advance-title {
      font-family: var(--font-headline);
      font-size: 1.45rem;
      color: var(--gold-bright);
      margin-bottom: 8px;
    }

    .advance-desc {
      font-size: 13px;
      line-height: 1.6;
      color: #d1d5db;
      margin-bottom: 20px;
    }

    .advance-btn {
      background: linear-gradient(135deg, var(--gold-bright), #b8860b);
      border: none;
      color: #111;
      font-size: 13px;
      font-weight: 700;
      padding: 8px 24px;
      border-radius: 20px;
      cursor: pointer;
      box-shadow: 0 0 16px var(--gold-glow);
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
      border: 1.5px solid var(--border-gold);
      border-radius: 12px;
      display: flex;
      flex-direction: column;
      overflow: hidden;
    }

    .compendium-modal-header {
      padding: 12px 20px;
      background: rgba(0, 0, 0, 0.5);
      border-bottom: 1px solid var(--border-gold);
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
      z-index: 700;
      display: none;
    }
  </style>
</head>
<body>

  <!-- ========================================================
       【序幕大厅：剧本杀模式选择界面 (Game Mode Selection)】
       ======================================================== -->
  <div id="mode-selection-portal">
    <div class="portal-banner">
      <div class="portal-emblem">★</div>
      <h1 class="portal-title">《中国近现代史纲要》全景时空沙盘</h1>
      <p class="portal-subtitle">时空航行管理局 · 沉浸式历史剧本杀闯关系统</p>
    </div>

    <div class="modes-deck">
      <!-- 选项 1：百年全景总览模式 -->
      <div class="mode-card" onclick="selectGameMode('sandbox')">
        <div class="mode-icon-circle">🌐</div>
        <h3 class="mode-title">百年全景总览模式</h3>
        <span class="mode-tagline">全图开放 · 自由推演</span>
        <p class="mode-desc">
          25 个战略战役据点全部解锁，跨越 1840 至 2026 百年时空。<br>
          随意点击探索，随心查阅历次党史会议与经典著作，适合考研冲刺期全面总揽与查漏补缺。
        </p>
        <button class="mode-enter-btn">进入自由总览沙盘 →</button>
      </div>

      <!-- 选项 2：历史剧本杀·沉浸征程模式 -->
      <div class="mode-card recommended" onclick="selectGameMode('campaign')">
        <div class="mode-icon-circle">⚔️</div>
        <h3 class="mode-title">历史剧本杀·时空征程模式</h3>
        <span class="mode-tagline">主动引导 · 随经历逐站解锁</span>
        <p class="mode-desc">
          从 1840 虎门销烟第一站启航，身临其境剧情破局。<br>
          战争迷雾覆盖未知据点，攻克核心真题后军线向前飞传，逐站解锁下一关，亲历领袖们的生死决断！
        </p>
        <button class="mode-enter-btn">开启时空剧本杀征程 →</button>
      </div>
    </div>
  </div>

  <!-- ========================================================
       【第一层：纯净战略大沙盘 (A方案一目了然)】
       ======================================================== -->
  <div id="map-stage-layer">
    <!-- 顶部 HUD (46px 高) -->
    <div id="hud-topbar">
      <div class="hud-pill">
        <span class="hud-star">★</span>
        <span class="hud-title">史纲时空沙盘</span>
        <span class="mode-indicator-badge" id="hud-mode-badge">征程模式</span>
      </div>

      <!-- 三大章节独立分层切换器 -->
      <div class="hud-pill">
        <button class="act-pill-btn active" id="act-btn-1" onclick="switchAct(1)">
          <span>Ⅰ 孙中山寻路篇</span>
          <span style="font-size:10px; opacity:0.8;">(01-06)</span>
        </button>
        <button class="act-pill-btn" id="act-btn-2" onclick="switchAct(2)">
          <span>Ⅱ 毛泽东破局篇</span>
          <span style="font-size:10px; opacity:0.8;">(07-21)</span>
        </button>
        <button class="act-pill-btn" id="act-btn-3" onclick="switchAct(3)">
          <span>Ⅲ 邓小平开新篇</span>
          <span style="font-size:10px; opacity:0.8;">(22-25)</span>
        </button>
        <button class="act-pill-btn" id="act-btn-all" onclick="switchAct(0)">
          <span>🌐 百年全览</span>
        </button>
      </div>

      <div class="hud-pill">
        <button class="hud-btn" onclick="openModePortal()">🚪 切换模式</button>
        <button class="hud-btn" onclick="openCompendium('meetings')">🏛️ 会议库</button>
        <button class="hud-btn" onclick="openCompendium('works')">📚 著作库</button>
        <button class="hud-btn" onclick="resetMapView()">🔄 视野复位</button>
        <span style="font-family:monospace; color:var(--gold-bright); font-size:11px;" id="hud-score">0 pts</span>
      </div>
    </div>

    <!-- 地图视口 (高精度微锐化) -->
    <div id="map-viewport">
      <svg id="sandtable-svg" viewBox="0 0 1376 768" preserveAspectRatio="xMidYMid slice">
        <defs>
          <filter id="crisp-sandtable-filter" x="0%" y="0%" width="100%" height="100%">
            <feConvolveMatrix order="3" kernelMatrix="0 -0.25 0  -0.25 2 -0.25  0 -0.25 0" preserveAlpha="true" />
            <feColorMatrix type="matrix" values="
              1.06 0.02 0.00 0.00 0.01
              0.02 0.98 0.00 0.00 0.01
              0.00 0.00 0.90 0.00 0.00
              0.00 0.00 0.00 1.00 0.00" />
          </filter>
        </defs>

        <image href="MAP_BG_PLACEHOLDER" width="1376" height="768" filter="url(#crisp-sandtable-filter)" />
        <g id="campaign-routes-layer"></g>
        <g id="campaign-pins-layer"></g>
      </svg>
    </div>

    <div id="hover-quick-card"></div>
  </div>

  <!-- ========================================================
       【第二层：全屏沉浸历史剧场 (C方案沉浸展厅 + 3D人物登台)】
       ======================================================== -->
  <div id="fullscreen-theater">
    <div class="theater-top-bar">
      <div class="theater-title-group">
        <span class="theater-seq-tag" id="theater-seq-tag">据点 01 / 25 · 第 1 幕</span>
        <h2 class="theater-main-title" id="theater-main-title">虎门销烟与鸦片战争</h2>
        <span class="theater-location-tag" id="theater-location-tag">广东·虎门</span>
      </div>

      <!-- 核心亮点：讲述人多重视角切换器 -->
      <div class="theater-narrator-switch-box" id="theater-narrator-switch-box"></div>

      <!-- 一键返回宏观沙盘大地图 -->
      <button class="theater-back-btn" onclick="exitTheaterToMap()">
        <span>✕</span>
        <span>返回战略沙盘大地图</span>
      </button>
    </div>

    <!-- 剧场主舞台 -->
    <div class="theater-main-stage">
      <!-- 左侧：3D沙盘与时代人物微缩舞台 -->
      <div class="theater-left-stage">
        <!-- 3D 战场微缩沙盘 -->
        <div class="theater-scene-card" onclick="zoomTheaterScene()">
          <div class="theater-scene-img-wrap">
            <img id="theater-scene-img" src="" alt="战役沙盘">
          </div>
          <div class="theater-scene-meta">
            <span style="font-size:12px; font-weight:700; color:var(--gold-bright);" id="theater-scene-label">★ 3D 微缩战役沙盘模型</span>
            <span style="font-size:11px; color:var(--text-sub);">点击可放大 4K 超清鉴赏</span>
          </div>
        </div>

        <!-- 时代主角 3D 肖像微缩展台 (聚光灯微缩人物雕塑) -->
        <div class="theater-hero-stage-card">
          <div class="theater-hero-spotlight-area" onclick="zoomTheaterHero()">
            <img id="theater-hero-img" src="" alt="时代主角雕像">
          </div>
          <div class="hero-statue-pedestal-strip">
            <span class="hero-statue-name" id="theater-hero-name">
              <span>👤</span>
              <span id="hero-display-name">林则徐</span>
            </span>
            <span class="hero-statue-costume" id="theater-hero-costume">时代装束</span>
          </div>
        </div>
      </div>

      <!-- 右侧：主角第一人称亲述与考研深度案卷长廊 -->
      <div class="theater-right-dossier">
        <!-- 主角第一人称亲述横幅 -->
        <div class="theater-speech-banner">
          <div class="speech-banner-header">
            <span class="speech-speaker-label">
              <span>🎙️ 历史主角亲历口述 ·</span>
              <span id="speech-banner-speaker">林则徐</span>
            </span>
            <button class="hud-btn" onclick="speakCurrentNarratorQuote()" style="background:rgba(255,215,0,0.15); border-color:var(--gold-bright); color:var(--gold-bright);">
              <span>🔊</span>
              <span>聆听口述原声</span>
            </button>
          </div>
          <p class="theater-quote-text" id="speech-banner-quote">“若鸦片一日未绝，本大臣一日不回！”</p>
          <div class="theater-focus-tip" id="speech-banner-focus">【亲历破局】：直面西方列强坚船利炮，首倡开眼看世界。</div>
        </div>

        <!-- 四维历史大纲因果深度解析 -->
        <div class="theater-block">
          <div class="theater-block-head">⚠️ 【时代危局】历史背景</div>
          <p class="theater-block-text" id="theater-crisis-text"></p>
        </div>

        <div class="theater-block">
          <div class="theater-block-head">⚡ 【历史抉择】领袖决断</div>
          <p class="theater-block-text" id="theater-decision-text"></p>
        </div>

        <div class="theater-block">
          <div class="theater-block-head">🔄 【成败因果】深层推演</div>
          <p class="theater-block-text" id="theater-result-text"></p>
        </div>

        <div class="theater-block" style="border-color: rgba(239, 68, 68, 0.4); background: rgba(239, 68, 68, 0.05);">
          <div class="theater-block-head" style="color:#f87171;">🚨 【考研命题高频陷阱预警】</div>
          <p class="theater-block-text" id="theater-traps-text" style="color:#fca5a5;"></p>
        </div>

        <div class="theater-block" style="border-color: rgba(255, 215, 0, 0.4); background: rgba(255, 215, 0, 0.05);">
          <div class="theater-block-head" style="color:var(--gold-bright);">🏆 官方大题提分金句背诵</div>
          <p class="theater-block-text" id="theater-gold-text" style="font-weight:700; color:#fef08a;"></p>
        </div>

        <!-- 考研真题即时检验卡片 -->
        <div class="theater-quiz-block">
          <div style="font-size:13px; font-weight:700; color:var(--gold-bright);" id="theater-quiz-q">⚔️ 考研实战真题检验:</div>
          <div class="quiz-options-list" id="theater-quiz-options"></div>
          <div class="quiz-result-box" id="theater-quiz-result"></div>
        </div>
      </div>
    </div>
  </div>

  <!-- 征程推进·军情捷报弹窗 -->
  <div id="campaign-advance-modal">
    <div class="advance-box">
      <div class="advance-badge">📜</div>
      <h2 class="advance-title" id="advance-modal-title">战役大捷 · 军情飞传！</h2>
      <p class="advance-desc" id="advance-modal-desc">
        恭喜攻克当前历史据点！前方战线正在向前延伸，下一个战略据点已破除迷雾正式点亮！
      </p>
      <button class="advance-btn" onclick="confirmAdvanceNextNode()">进军下一战略据点 →</button>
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

    /* 全局模式状态 */
    let gameMode = 'campaign'; // 'campaign' (征程逐站解锁模式) 或 'sandbox' (自由总览模式)
    let campaignUnlockedStep = 1; // 征程模式下已解锁的最大关卡数 (1~25)
    let currentNodeId = 'humen_1840';
    let currentAct = 1; // 1: 孙中山寻路篇; 2: 毛泽东破局篇; 3: 邓小平开新篇; 0: 全景总览
    let currentHeroIndex = 0;
    let score = 0;

    let mapScale = 1;
    let mapPanX = 0;
    let mapPanY = 0;
    let isDragging = false;
    let startDragX = 0;
    let startDragY = 0;

    /* Web Audio API 战术音效引擎 */
    let audioCtx = null;
    function getAudioCtx() {
      if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
      if (audioCtx.state === 'suspended') audioCtx.resume();
      return audioCtx;
    }

    function playDeepGong() {
      try {
        const ctx = getAudioCtx();
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.type = 'sine';
        osc.frequency.setValueAtTime(140, ctx.currentTime);
        osc.frequency.exponentialRampToValueAtTime(70, ctx.currentTime + 1.2);
        gain.gain.setValueAtTime(0.3, ctx.currentTime);
        gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 1.2);
        osc.connect(gain);
        gain.connect(ctx.destination);
        osc.start();
        osc.stop(ctx.currentTime + 1.2);
      } catch(e) {}
    }

    function playHornChime() {
      try {
        const ctx = getAudioCtx();
        [329.63, 440.00, 554.37, 659.25].forEach((freq, idx) => {
          const osc = ctx.createOscillator();
          const gain = ctx.createGain();
          osc.type = 'triangle';
          osc.frequency.setValueAtTime(freq, ctx.currentTime + idx * 0.09);
          gain.gain.setValueAtTime(0.18, ctx.currentTime + idx * 0.09);
          gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + idx * 0.09 + 0.35);
          osc.connect(gain);
          gain.connect(ctx.destination);
          osc.start(ctx.currentTime + idx * 0.09);
          osc.stop(ctx.currentTime + idx * 0.09 + 0.35);
        });
      } catch(e) {}
    }

    /* 模式选择入口 */
    function selectGameMode(mode) {
      gameMode = mode;
      playDeepGong();

      const portal = document.getElementById('mode-selection-portal');
      portal.classList.add('portal-closed');

      const modeBadge = document.getElementById('hud-mode-badge');
      if (mode === 'campaign') {
        modeBadge.textContent = '时空征程';
        modeBadge.style.background = '#d32f2f';
        campaignUnlockedStep = Math.max(campaignUnlockedStep, 1);
        switchAct(1);
        showToast('⚔️ 征程模式已启航！第一战：1840 虎门销烟');
      } else {
        modeBadge.textContent = '自由总览';
        modeBadge.style.background = '#2563eb';
        campaignUnlockedStep = 25; // 全解锁
        switchAct(0); // 默认百年全景
        showToast('🌐 自由总览模式已开启：全图据点自由探索');
      }

      renderMapElements();
    }

    function openModePortal() {
      document.getElementById('mode-selection-portal').classList.remove('portal-closed');
    }

    /* 地图平移缩放 */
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
        const factor = e.deltaY < 0 ? 1.08 : 0.92;
        mapScale = Math.min(Math.max(mapScale * factor, 0.75), 1.8);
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

    /* 三大章节完全独立分层渲染 (支持进程模式迷雾控制) */
    function renderMapElements() {
      const routesLayer = document.getElementById('campaign-routes-layer');
      const pinsLayer = document.getElementById('campaign-pins-layer');

      const act1 = NODES.filter(n => n.act === 1);
      const act2 = NODES.filter(n => n.act === 2);
      const act3 = NODES.filter(n => n.act === 3);

      function buildPath(arr) {
        if (gameMode === 'campaign') {
          // 征程模式下，只绘制已解锁关卡之间的路线
          const visibleArr = arr.filter((n, idx) => {
            const globalIdx = NODES.findIndex(x => x.id === n.id);
            return globalIdx < campaignUnlockedStep;
          });
          return visibleArr.reduce((acc, curr, i) => i === 0 ? `M ${curr.x} ${curr.y}` : `${acc} L ${curr.x} ${curr.y}`, '');
        } else {
          return arr.reduce((acc, curr, i) => i === 0 ? `M ${curr.x} ${curr.y}` : `${acc} L ${curr.x} ${curr.y}`, '');
        }
      }

      let routesHtml = '';
      const showAct1 = currentAct === 1 || currentAct === 0;
      const showAct2 = currentAct === 2 || currentAct === 0;
      const showAct3 = currentAct === 3 || currentAct === 0;

      if (showAct1) {
        routesHtml += `<path d="${buildPath(act1)}" class="campaign-route-line" stroke="#ffd700" stroke-width="2.2" stroke-dasharray="5,6" opacity="${currentAct === 1 ? '0.9' : '0.4'}" />`;
      }
      if (showAct2) {
        routesHtml += `<path d="${buildPath(act2)}" class="campaign-route-line" stroke="#ef4444" stroke-width="2.6" stroke-dasharray="6,4" opacity="${currentAct === 2 ? '0.95' : '0.4'}" />`;
      }
      if (showAct3) {
        routesHtml += `<path d="${buildPath(act3)}" class="campaign-route-line" stroke="#38bdf8" stroke-width="2.2" stroke-dasharray="5,6" opacity="${currentAct === 3 ? '0.9' : '0.4'}" />`;
      }
      routesLayer.innerHTML = routesHtml;

      let pinsHtml = '';
      NODES.forEach((node, index) => {
        const belongsToCurrentAct = currentAct === 0 || node.act === currentAct;
        if (!belongsToCurrentAct) return;

        const isCurrent = node.id === currentNodeId;
        const seq = String(index + 1).padStart(2, '0');
        const flagColor = node.act === 1 ? '#d4af37' : (node.act === 2 ? '#d32f2f' : '#2563eb');
        
        // 征程模式下是否处于迷雾锁定中
        const isLocked = gameMode === 'campaign' && index >= campaignUnlockedStep;

        pinsHtml += `
          <g class="tactical-flag-pin ${isCurrent ? 'active' : ''} ${isLocked ? 'locked-fog' : ''}" 
             id="pin-${node.id}" 
             transform="translate(${node.x}, ${node.y})"
             onclick="onPinClicked('${node.id}', ${index})"
             onmouseenter="onPinHover('${node.id}', ${isLocked}, event)"
             onmouseleave="onPinLeave()">
            
            ${isLocked ? '' : `<circle cx="0" cy="0" r="8" fill="none" stroke="${flagColor}" class="pin-pulse-gold" />`}
            
            <g class="pin-inner">
              <line x1="0" y1="0" x2="0" y2="-24" stroke="${isLocked ? '#6b7280' : '#f3f4f6'}" stroke-width="1.8" stroke-linecap="round" />
              <path d="M 0 -24 L 20 -18 L 0 -12 Z" fill="${isLocked ? '#4b5563' : flagColor}" stroke="${isLocked ? '#9ca3af' : '#ffd700'}" stroke-width="1.2" />
              <text x="6" y="-16" font-size="7.5" font-weight="bold" fill="#ffffff" font-family="monospace">${isLocked ? '🔒' : seq}</text>
              
              <text x="0" y="14" class="pin-text-label" text-anchor="middle" fill="${isLocked ? '#9ca3af' : '#ffd700'}">
                ${isLocked ? '【未破局】' : (node.year + ' ' + node.title.slice(0, 4))}
              </text>
            </g>
          </g>
        `;
      });
      pinsLayer.innerHTML = pinsHtml;
    }

    function onPinClicked(nodeId, nodeIndex) {
      if (gameMode === 'campaign' && nodeIndex >= campaignUnlockedStep) {
        showToast('🔒 战役迷雾阻隔！请先攻克前置历史据点');
        return;
      }
      enterTheaterForNode(nodeId);
    }

    function onPinHover(nodeId, isLocked, e) {
      const node = NODES.find(n => n.id === nodeId);
      if (!node) return;
      const card = document.getElementById('hover-quick-card');
      if (isLocked) {
        card.innerHTML = `<strong>🔒 战争迷雾锁定</strong><br><span style="font-size:11px; color:#9ca3af;">需完成前置据点真题方可破局解锁</span>`;
      } else {
        card.innerHTML = `<strong>${node.year} · ${node.title}</strong><br><span style="font-size:11px; color:#9ca3af;">📍 ${node.location} · 点击进入全屏沉浸剧场</span>`;
      }
      card.style.display = 'block';
      card.style.left = `${e.clientX}px`;
      card.style.top = `${e.clientY}px`;
    }

    function onPinLeave() {
      document.getElementById('hover-quick-card').style.display = 'none';
    }

    /* 三大章节独立分层切换 */
    function switchAct(actNum) {
      currentAct = actNum;

      ['1', '2', '3', 'all'].forEach(a => {
        const btn = document.getElementById(`act-btn-${a}`);
        if (btn) btn.classList.toggle('active', (a === 'all' && actNum === 0) || a === String(actNum));
      });

      if (actNum === 1) {
        mapScale = 1.15;
        mapPanX = -50;
        mapPanY = -80;
      } else if (actNum === 2) {
        mapScale = 1.18;
        mapPanX = -80;
        mapPanY = -40;
      } else if (actNum === 3) {
        mapScale = 1.12;
        mapPanX = -60;
        mapPanY = -60;
      } else {
        mapScale = 1.0;
        mapPanX = 0;
        mapPanY = 0;
      }

      applyMapTransform();
      renderMapElements();
    }

    /* 进入全屏时代剧场 */
    function enterTheaterForNode(nodeId) {
      const node = NODES.find(n => n.id === nodeId);
      if (!node) return;

      currentNodeId = nodeId;
      currentHeroIndex = 0;

      onPinLeave();

      const nodeIdx = NODES.findIndex(n => n.id === nodeId);
      document.getElementById('theater-seq-tag').textContent = `据点 ${String(nodeIdx + 1).padStart(2, '0')} / 25 · 第 ${node.act} 幕`;
      document.getElementById('theater-main-title').textContent = `${node.year} · ${node.title}`;
      document.getElementById('theater-location-tag').textContent = `📍 ${node.location}`;

      const sceneB64 = DIORAMA_DATA[node.scene_img_key] || DIORAMA_DATA['humen'];
      document.getElementById('theater-scene-img').src = sceneB64;
      document.getElementById('theater-scene-label').textContent = `★ 3D 微缩战役沙盘: ${node.location}`;

      renderNarratorSwitcher(node);
      updateCurrentNarratorView(node);

      document.getElementById('theater-crisis-text').textContent = node.cause_crisis;
      document.getElementById('theater-decision-text').textContent = node.cause_decision;
      document.getElementById('theater-result-text').textContent = node.cause_result;
      document.getElementById('theater-traps-text').textContent = node.exam_traps;
      document.getElementById('theater-gold-text').textContent = node.gold_quote;

      renderTheaterQuiz(node);

      document.getElementById('map-stage-layer').classList.add('hidden-stage');
      document.getElementById('fullscreen-theater').classList.add('active');
    }

    /* 渲染多重视角切换器 */
    function renderNarratorSwitcher(node) {
      const box = document.getElementById('theater-narrator-switch-box');
      if (!node.heroes || node.heroes.length === 0) {
        box.innerHTML = '';
        return;
      }

      let html = '';
      node.heroes.forEach((h, idx) => {
        const isActive = idx === currentHeroIndex;
        html += `
          <button class="narrator-tab-btn ${isActive ? 'active' : ''}" onclick="switchNarrator(${idx})">
            <span>👤</span>
            <span>${h.name}</span>
          </button>
        `;
      });
      box.innerHTML = html;
    }

    function switchNarrator(idx) {
      const node = NODES.find(n => n.id === currentNodeId);
      if (!node || !node.heroes || !node.heroes[idx]) return;

      currentHeroIndex = idx;
      renderNarratorSwitcher(node);
      updateCurrentNarratorView(node);

      speakCurrentNarratorQuote();
      showToast(`已切换至【${node.heroes[idx].name}】讲述视角`);
    }

    function updateCurrentNarratorView(node) {
      const hero = node.heroes[currentHeroIndex] || node.heroes[0];
      const heroData = HERO_DIORAMA_DATA[hero.hero_img_key] || HERO_DIORAMA_DATA['mao_1928_1935'];

      document.getElementById('theater-hero-img').src = heroData.b64;
      document.getElementById('hero-display-name').textContent = hero.name;
      document.getElementById('theater-hero-costume').textContent = hero.costume;

      document.getElementById('speech-banner-speaker').textContent = hero.name;
      document.getElementById('speech-banner-quote').textContent = `“${hero.quote}”`;
      document.getElementById('speech-banner-focus').textContent = hero.focus;
    }

    /* 拟真人物声学参数朗读引擎 (贴合人物年龄与身份) */
    function speakCurrentNarratorQuote() {
      const node = NODES.find(n => n.id === currentNodeId);
      if (!node || !node.heroes) return;
      const hero = node.heroes[currentHeroIndex] || node.heroes[0];
      const vConfig = hero.voice_config || { pitch: 0.9, rate: 0.95 };

      if ('speechSynthesis' in window) {
        window.speechSynthesis.cancel();
        const ut = new SpeechSynthesisUtterance(hero.quote);
        ut.lang = 'zh-CN';
        ut.pitch = vConfig.pitch || 0.9;
        ut.rate = vConfig.rate || 0.95;
        window.speechSynthesis.speak(ut);
      }
    }

    function exitTheaterToMap() {
      if ('speechSynthesis' in window) window.speechSynthesis.cancel();
      document.getElementById('fullscreen-theater').classList.remove('active');
      document.getElementById('map-stage-layer').classList.remove('hidden-stage');
      showToast('已返回中国历史战略沙盘');
    }

    function renderTheaterQuiz(node) {
      const qEl = document.getElementById('theater-quiz-q');
      const optList = document.getElementById('theater-quiz-options');
      const resBox = document.getElementById('theater-quiz-result');

      qEl.textContent = `⚔️ 考研实战真题检验: ${node.question}`;
      resBox.style.display = 'none';

      let html = '';
      node.options.forEach((opt, idx) => {
        const letter = String.fromCharCode(65 + idx);
        html += `<button class="quiz-opt-btn" onclick="checkTheaterQuiz(${idx})"><strong>${letter}.</strong> ${opt}</button>`;
      });
      optList.innerHTML = html;
    }

    function checkTheaterQuiz(selectedIdx) {
      const node = NODES.find(n => n.id === currentNodeId);
      if (!node) return;

      const btns = document.querySelectorAll('.quiz-opt-btn');
      const resBox = document.getElementById('theater-quiz-result');
      btns.forEach(b => b.disabled = true);

      const currIdx = NODES.findIndex(n => n.id === currentNodeId);

      if (selectedIdx === node.answer) {
        btns[selectedIdx].classList.add('correct');
        score += 50;
        document.getElementById('hud-score').textContent = `${score} pts`;
        resBox.style.display = 'block';
        resBox.style.background = 'rgba(16, 185, 129, 0.15)';
        resBox.style.color = '#34d399';
        resBox.innerHTML = `<strong>★ 回答正确！(+50星火)</strong> ${node.explanation}`;

        playHornChime();

        // 征程模式下：若攻克当前最大关卡，触发军情飞报并向前推进！
        if (gameMode === 'campaign' && currIdx + 1 === campaignUnlockedStep && campaignUnlockedStep < 25) {
          setTimeout(() => {
            triggerCampaignAdvance(currIdx);
          }, 900);
        } else {
          showToast('答题正确！据点战役告捷');
        }
      } else {
        btns[selectedIdx].classList.add('wrong');
        btns[node.answer].classList.add('correct');
        resBox.style.display = 'block';
        resBox.style.background = 'rgba(239, 68, 68, 0.15)';
        resBox.style.color = '#f87171';
        resBox.innerHTML = `<strong>⚠️ 答错提示：</strong> 正确为 ${String.fromCharCode(65 + node.answer)}。<br>${node.explanation}`;
      }
    }

    /* 触发军情飞报并向下一据点延伸 */
    function triggerCampaignAdvance(currIdx) {
      campaignUnlockedStep = currIdx + 2; // 解锁下一关
      const nextNode = NODES[currIdx + 1];

      document.getElementById('advance-modal-title').textContent = `战役告捷 · 军情飞传！`;
      document.getElementById('advance-modal-desc').innerHTML = `
        您已成功攻克 <strong>【${NODES[currIdx].year} ${NODES[currIdx].title}】</strong>！<br>
        历史车轮滚滚向前，战略路线正在向下一战线延伸：<br>
        <span style="color:var(--gold-bright); font-size:15px; font-weight:700;">第 ${currIdx + 2} 据点：${nextNode.year} · ${nextNode.title} (破除迷雾正式点亮！)</span>
      `;
      document.getElementById('campaign-advance-modal').classList.add('active');
    }

    function confirmAdvanceNextNode() {
      document.getElementById('campaign-advance-modal').classList.remove('active');
      exitTheaterToMap();

      // 如果下一关跨幕，自动切换幕次
      const nextIdx = campaignUnlockedStep - 1;
      const nextNode = NODES[nextIdx];
      if (nextNode && nextNode.act !== currentAct && currentAct !== 0) {
        switchAct(nextNode.act);
      } else {
        renderMapElements();
      }

      showToast(`⚡ 前方战线已推进至：${nextNode.year} ${nextNode.title}`);
    }

    function zoomTheaterScene() {
      const node = NODES.find(n => n.id === currentNodeId);
      if (!node) return;
      openLightbox(DIORAMA_DATA[node.scene_img_key] || DIORAMA_DATA['humen']);
    }

    function zoomTheaterHero() {
      const node = NODES.find(n => n.id === currentNodeId);
      if (!node || !node.heroes) return;
      const hero = node.heroes[currentHeroIndex] || node.heroes[0];
      const heroData = HERO_DIORAMA_DATA[hero.hero_img_key] || HERO_DIORAMA_DATA['mao_1928_1935'];
      openLightbox(heroData.b64);
    }

    function openLightbox(src) {
      document.getElementById('lightbox-img').src = src;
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
      setTimeout(() => t.style.display = 'none', 2600);
    }

    window.addEventListener('DOMContentLoaded', () => {
      initMapPanZoom();
      // 开局显示模式选择大厅
    });
  </script>
</body>
</html>
"""

html_template = html_template.replace('MAP_BG_PLACEHOLDER', map_bg_b64)
html_template = html_template.replace('SCENES_DIORAMA_PLACEHOLDER', json.dumps(scenes_diorama_dict, ensure_ascii=False))
html_template = html_template.replace('HERO_DIORAMA_PLACEHOLDER', json.dumps(hero_diorama_dict, ensure_ascii=False))
html_template = html_template.replace('NODES_DATA_PLACEHOLDER', json.dumps(nodes_data, ensure_ascii=False))
html_template = html_template.replace('DRAWER_DATA_PLACEHOLDER', json.dumps(drawer_data, ensure_ascii=False))

with open('考研史纲全景交互沙盘.html', 'w', encoding='utf-8') as f:
    f.write(html_template)

with open('史纲沙盘_剧本杀终极版.html', 'w', encoding='utf-8') as f:
    f.write(html_template)

print("Saved Story Murder-Mystery Sandtable Edition to 考研史纲全景交互沙盘.html & 史纲沙盘_剧本杀终极版.html!")
