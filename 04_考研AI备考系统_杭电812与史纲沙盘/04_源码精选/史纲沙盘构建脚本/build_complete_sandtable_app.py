# coding: utf-8
import os
import json
import base64

print("=== Starting build_complete_sandtable_app.py ===")

# 1. Base64 encode images
def get_b64(path):
    with open(path, 'rb') as f:
        return 'data:image/jpeg;base64,' + base64.b64encode(f.read()).decode('utf-8')

print("Encoding 3D Sandtable base map...")
b64_sandtable = get_b64('modern_chinese_history_3d_sandtable.jpg')

print("Encoding 3D Diorama closeup images...")
diorama_file_map = {
    'humen': 'diorama_humen.jpg',
    'nanjing_early': 'diorama_humen.jpg',
    'wuchang_1911': 'diorama_wuchang.jpg',
    'guangzhou_coop': 'diorama_wuchang.jpg',
    'beijing_1921': 'diorama_redboat.jpg',
    'hankou_wenjiashi': 'diorama_wuchang.jpg',
    'jinggangshan': 'diorama_jinggangshan.jpg',
    'zunyi_1935': 'diorama_zunyi.jpg',
    'yanan_1937': 'diorama_yanan.jpg',
    'xibaipo_1949': 'diorama_xibaipo.jpg',
    'beijing_1949_1956': 'diorama_beijing.jpg',
    'beijing_1978': 'diorama_beijing.jpg',
    'shenzhen_1992': 'diorama_shenzhen.jpg',
    'beijing_new_era': 'diorama_beijing.jpg'
}

cached_images = {}
for fname in set(diorama_file_map.values()):
    cached_images[fname] = get_b64(fname)

diorama_data_json = {}
for cid, fname in diorama_file_map.items():
    diorama_data_json[cid] = cached_images[fname]

# 2. Checkpoints Data & Coordinates
from builder_parts.part3_checkpoints import CHECKPOINTS_DATA
from builder_parts.part4_drawer_data import DRAWER_DATA_DICT

coords_map = {
    "humen": (795, 635),
    "nanjing_early": (960, 440),
    "wuchang_1911": (825, 442),
    "guangzhou_coop": (795, 645),
    "beijing_1921": (1045, 445),
    "hankou_wenjiashi": (825, 455),
    "jinggangshan": (815, 535),
    "zunyi_1935": (692, 472),
    "yanan_1937": (706, 315),
    "xibaipo_1949": (885, 345),
    "beijing_1949_1956": (990, 270),
    "beijing_1978": (990, 270),
    "shenzhen_1992": (975, 575),
    "beijing_new_era": (990, 270)
}

tag_labels = {
    "humen": "虎门销烟",
    "nanjing_early": "天京悲歌",
    "wuchang_1911": "辛亥革命",
    "guangzhou_coop": "国共合作",
    "beijing_1921": "中共一大",
    "hankou_wenjiashi": "八七惊雷",
    "jinggangshan": "井冈星火",
    "zunyi_1935": "遵义会议",
    "yanan_1937": "延安宝塔",
    "xibaipo_1949": "进京赶考",
    "beijing_1949_1956": "新中国成立",
    "beijing_1978": "伟大转折",
    "shenzhen_1992": "特区春潮",
    "beijing_new_era": "史纲总揽"
}

for cp in CHECKPOINTS_DATA:
    cid = cp["id"]
    if cid in coords_map:
        cp["x"], cp["y"] = coords_map[cid]
    cp["tag"] = tag_labels.get(cid, cp["name"])

checkpoints_json_str = json.dumps(CHECKPOINTS_DATA, ensure_ascii=False)
drawer_data_json_str = json.dumps(DRAWER_DATA_DICT, ensure_ascii=False)
diorama_json_str = json.dumps(diorama_data_json, ensure_ascii=False)

print("Preparing full CSS and HTML template...")

# 3. CSS Template
CSS_TEXT = """
  :root {
    --bg-base: #070a10;
    --bg-panel: #111622;
    --bg-panel-trans: rgba(14, 18, 28, 0.88);
    --bg-panel-elevated: #182030;
    --border-bronze: #8a6d3b;
    --border-bronze-light: #c59b27;
    --border-dark: #202738;
    --text-main: #f0ece1;
    --text-sub: #b0a998;
    --text-muted: #787265;
    --gold-primary: #e5b044;
    --gold-bright: #ffd466;
    --gold-dim: #7a5e23;
    --red-banner: #b82d24;
    --red-bright: #e6392f;
    --blue-sub: #2d6175;
    --blue-bright: #4893b0;
    --green-suc: #2e7d4f;
    --green-bright: #43a86d;
    --font-headline: "Songti SC", "STSong", "Noto Serif CJK SC", "Source Han Serif SC", "SimSun", Georgia, serif;
    --font-body: -apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
    --font-mono: "SF Mono", "Geist Mono", "Menlo", monospace;
    --radius-sm: 3px;
    --radius-md: 6px;
    --radius-lg: 10px;
  }

  * { box-sizing: border-box; margin: 0; padding: 0; }

  html, body {
    width: 100vw;
    height: 100vh;
    margin: 0;
    padding: 0;
    overflow: hidden;
    background: var(--bg-base);
    color: var(--text-main);
    font-family: var(--font-body);
    user-select: none;
    -webkit-user-select: none;
  }

  /* Fullscreen Viewport */
  .app-viewport {
    width: 100vw;
    height: 100vh;
    position: relative;
    overflow: hidden;
  }

  /* Sandtable Viewport & SVG */
  #map-viewport {
    position: absolute;
    inset: 0;
    width: 100vw;
    height: 100vh;
    z-index: 1;
    overflow: hidden;
    background: #080c14;
    cursor: grab;
  }
  #map-viewport:active {
    cursor: grabbing;
  }

  .sandtable-svg {
    width: 100%;
    height: 100%;
    display: block;
    pointer-events: all;
  }

  /* Minimalist Tactical Header (Top Bar matching Reference Image) */
  .top-header {
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 54px;
    background: linear-gradient(180deg, rgba(8, 12, 18, 0.94) 0%, rgba(8, 12, 18, 0.78) 75%, transparent 100%);
    backdrop-filter: blur(12px);
    border-bottom: 1px solid rgba(138, 109, 59, 0.35);
    padding: 0 24px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    z-index: 30;
  }

  .title-group {
    display: flex;
    align-items: center;
    gap: 12px;
  }

  .main-title {
    font-family: var(--font-headline);
    font-size: 18px;
    font-weight: 700;
    color: var(--gold-bright);
    letter-spacing: 0.06em;
    text-shadow: 0 2px 8px rgba(0,0,0,0.8);
    display: flex;
    align-items: center;
    gap: 8px;
  }

  .sub-badge {
    font-family: var(--font-body);
    font-size: 11px;
    font-weight: 600;
    color: var(--gold-primary);
    background: rgba(138, 109, 59, 0.25);
    border: 1px solid var(--border-bronze);
    padding: 2px 7px;
    border-radius: var(--radius-sm);
  }

  .sub-tagline {
    font-size: 11px;
    color: var(--text-muted);
    border-left: 1px solid var(--border-dark);
    padding-left: 10px;
    white-space: nowrap;
  }

  /* Act Perspective Switcher in Center of Top Bar */
  .act-nav-bar {
    display: flex;
    align-items: center;
    gap: 6px;
    background: rgba(10, 14, 22, 0.85);
    padding: 3px 6px;
    border-radius: 4px;
    border: 1px solid var(--border-dark);
  }

  .act-btn {
    background: transparent;
    border: 1px solid transparent;
    padding: 5px 12px;
    border-radius: 3px;
    cursor: pointer;
    display: flex;
    align-items: center;
    gap: 6px;
    color: var(--text-sub);
    font-size: 12px;
    font-weight: 600;
    transition: all 0.18s ease;
    white-space: nowrap;
  }
  .act-btn:hover {
    color: var(--text-main);
    background: rgba(255, 255, 255, 0.06);
  }
  .act-btn.active {
    background: rgba(122, 94, 35, 0.45);
    color: var(--gold-bright);
    border-color: var(--gold-bright);
    box-shadow: 0 0 10px rgba(229, 176, 68, 0.3);
  }

  /* Header Right Controls */
  .header-controls {
    display: flex;
    align-items: center;
    gap: 10px;
  }

  .stat-badge {
    display: flex;
    align-items: center;
    gap: 6px;
    background: rgba(14, 18, 28, 0.9);
    border: 1px solid var(--border-dark);
    padding: 4px 10px;
    border-radius: var(--radius-sm);
    font-size: 11px;
  }
  .stat-lbl { color: var(--text-muted); }
  .stat-val { font-family: var(--font-mono); font-weight: 700; color: var(--gold-bright); }

  .btn-action {
    background: rgba(22, 28, 40, 0.9);
    border: 1px solid var(--border-bronze);
    color: var(--gold-primary);
    padding: 5px 12px;
    font-size: 12px;
    font-weight: 600;
    border-radius: var(--radius-sm);
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    transition: all 0.2s ease;
  }
  .btn-action:hover {
    background: rgba(122, 94, 35, 0.4);
    border-color: var(--gold-bright);
    color: #fff;
    box-shadow: 0 0 10px rgba(229, 176, 68, 0.3);
  }
  .btn-action.btn-gold {
    background: linear-gradient(135deg, rgba(168, 121, 34, 0.9), rgba(107, 77, 19, 0.9));
    color: #fff;
    border-color: var(--gold-bright);
  }

  /* Floating Left Palette (Matching Reference Image) */
  .floating-left-palette {
    position: absolute;
    top: 72px;
    left: 20px;
    width: 126px;
    z-index: 25;
    display: flex;
    flex-direction: column;
    gap: 8px;
  }

  .side-panel-box {
    background: var(--bg-panel-trans);
    backdrop-filter: blur(14px);
    border: 1px solid var(--border-bronze);
    border-radius: var(--radius-md);
    padding: 6px;
    display: flex;
    flex-direction: column;
    gap: 4px;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.65);
  }

  .palette-btn {
    width: 100%;
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 7px 10px;
    background: transparent;
    border: 1px solid transparent;
    border-radius: 4px;
    color: var(--text-sub);
    font-size: 12px;
    font-weight: 500;
    cursor: pointer;
    transition: all 0.15s ease;
    text-align: left;
  }
  .palette-btn:hover {
    background: rgba(229, 176, 68, 0.12);
    color: var(--gold-bright);
    border-color: rgba(229, 176, 68, 0.25);
  }
  .palette-btn.active {
    background: rgba(122, 94, 35, 0.45);
    color: #fff;
    border-color: var(--gold-bright);
    box-shadow: 0 0 8px rgba(229, 176, 68, 0.3);
  }

  .zoom-controls-strip {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 2px 4px;
    background: rgba(8, 12, 18, 0.7);
    border-radius: 4px;
    border: 1px solid var(--border-dark);
  }

  .zoom-mini-btn {
    background: transparent;
    border: none;
    color: var(--text-sub);
    font-size: 13px;
    padding: 3px 8px;
    cursor: pointer;
    border-radius: 2px;
    transition: all 0.15s;
  }
  .zoom-mini-btn:hover {
    color: var(--gold-bright);
    background: rgba(255,255,255,0.08);
  }

  /* Floating Right Timeline (Matching Reference Image) */
  .floating-right-timeline {
    position: absolute;
    top: 72px;
    right: 20px;
    bottom: 78px;
    width: 210px;
    z-index: 25;
    background: var(--bg-panel-trans);
    backdrop-filter: blur(14px);
    border: 1px solid var(--border-bronze);
    border-radius: var(--radius-md);
    padding: 14px 10px;
    display: flex;
    flex-direction: column;
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.7);
  }

  .timeline-header-row {
    display: flex;
    align-items: center;
    gap: 8px;
    padding-bottom: 8px;
    border-bottom: 1px solid var(--border-dark);
    font-family: var(--font-headline);
    font-size: 13px;
    font-weight: 700;
    color: var(--gold-bright);
    letter-spacing: 0.05em;
  }

  .timeline-scroll-area {
    flex: 1;
    overflow-y: auto;
    padding: 10px 4px 10px 2px;
    display: flex;
    flex-direction: column;
    gap: 4px;
    position: relative;
  }
  .timeline-scroll-area::-webkit-scrollbar { width: 4px; }
  .timeline-scroll-area::-webkit-scrollbar-thumb { background: var(--border-bronze); border-radius: 2px; }

  .timeline-item-row {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 5px 8px;
    border-radius: 4px;
    cursor: pointer;
    transition: all 0.15s ease;
    border-left: 2px solid transparent;
  }
  .timeline-item-row:hover {
    background: rgba(229, 176, 68, 0.12);
  }
  .timeline-item-row.active {
    background: rgba(122, 94, 35, 0.35);
    border-left: 2px solid var(--gold-bright);
  }

  .timeline-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: var(--gold-dim);
    border: 1px solid var(--gold-primary);
    flex-shrink: 0;
  }
  .timeline-item-row.active .timeline-dot {
    background: var(--gold-bright);
    box-shadow: 0 0 6px var(--gold-bright);
  }

  .timeline-year {
    font-family: var(--font-mono);
    font-size: 11px;
    font-weight: 700;
    color: var(--gold-primary);
    flex-shrink: 0;
  }
  .timeline-name {
    font-size: 11px;
    color: var(--text-sub);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .timeline-item-row.active .timeline-name,
  .timeline-item-row:hover .timeline-name {
    color: #fff;
  }

  .timeline-footer-action {
    padding-top: 10px;
    border-top: 1px solid var(--border-dark);
  }

  .btn-explore-trigger {
    width: 100%;
    padding: 8px 12px;
    background: linear-gradient(135deg, rgba(148, 105, 20, 0.8), rgba(90, 64, 12, 0.9));
    border: 1.5px solid var(--gold-bright);
    border-radius: var(--radius-sm);
    color: #fff;
    font-size: 12px;
    font-weight: 700;
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    transition: all 0.2s ease;
    box-shadow: 0 4px 15px rgba(0,0,0,0.5);
  }
  .btn-explore-trigger:hover {
    background: linear-gradient(135deg, #c59b27, #8a6d3b);
    box-shadow: 0 0 16px rgba(229, 176, 68, 0.45);
  }

  /* Theater Bottom Floating Dock (Time Scrubber) */
  .theater-bottom-dock {
    position: absolute;
    bottom: 14px;
    left: 50%;
    transform: translateX(-50%);
    width: min(840px, 92vw);
    background: var(--bg-panel-trans);
    backdrop-filter: blur(14px);
    border: 1.5px solid var(--border-bronze);
    border-radius: var(--radius-sm);
    padding: 8px 16px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    z-index: 25;
    box-shadow: 0 8px 25px rgba(0,0,0,0.7);
  }

  .time-scrubber-inner {
    flex: 1;
    display: flex;
    align-items: center;
    gap: 12px;
  }

  .year-val-display {
    font-family: var(--font-mono);
    font-size: 13px;
    font-weight: 700;
    color: var(--gold-bright);
    min-width: 48px;
  }

  .time-slider-track {
    flex: 1;
    accent-color: var(--gold-bright);
    cursor: pointer;
    height: 4px;
  }

  .time-pill-strip {
    display: flex;
    align-items: center;
    gap: 6px;
    overflow-x: auto;
    max-width: 440px;
  }
  .time-pill-strip::-webkit-scrollbar { height: 3px; }
  .time-pill-strip::-webkit-scrollbar-thumb { background: var(--border-bronze); }

  .time-pill-btn {
    background: rgba(14, 18, 28, 0.85);
    border: 1px solid var(--border-dark);
    padding: 3px 8px;
    border-radius: 2px;
    color: var(--text-sub);
    font-size: 11px;
    cursor: pointer;
    white-space: nowrap;
    transition: all 0.15s;
  }
  .time-pill-btn:hover {
    color: #fff;
    border-color: var(--gold-bright);
  }
  .time-pill-btn.active {
    background: rgba(122, 94, 35, 0.5);
    color: var(--gold-bright);
    border-color: var(--gold-bright);
    font-weight: 700;
  }

  /* SVG Map Nodes: Tactical Flagpole Pins (Pure Flags, Zero Black Circles) */
  .tactical-flag-pin {
    cursor: pointer;
    transition: transform 0.22s cubic-bezier(0.16, 1, 0.3, 1), filter 0.22s ease;
  }
  .tactical-flag-pin:hover {
    transform: scale(1.15);
    filter: drop-shadow(0 0 10px rgba(229, 176, 68, 0.7));
  }
  .tactical-flag-pin.active {
    transform: scale(1.22);
    filter: drop-shadow(0 0 14px rgba(229, 176, 68, 0.9));
  }

  /* Animated Marching Route Lines */
  .march-line-animated {
    stroke-dasharray: 8 6;
    animation: marchDash 2.4s linear infinite;
  }
  @keyframes marchDash {
    from { stroke-dashoffset: 28; }
    to { stroke-dashoffset: 0; }
  }

  /* Commander's Tactical Dossier Drawer (Slide-in from Right) */
  .dossier-card {
    position: absolute;
    top: 0;
    right: 0;
    bottom: 0;
    width: min(520px, 94vw);
    background: rgba(12, 16, 24, 0.96);
    backdrop-filter: blur(18px);
    border-left: 2px solid var(--gold-bright);
    box-shadow: -15px 0 50px rgba(0,0,0,0.85);
    z-index: 60;
    overflow-y: auto;
    padding: 20px 22px 40px 22px;
    display: flex;
    flex-direction: column;
    gap: 16px;
    transform: translateX(105%);
    transition: transform 0.36s cubic-bezier(0.16, 1, 0.3, 1);
  }
  .dossier-card.active {
    transform: translateX(0);
  }

  .dossier-card::-webkit-scrollbar { width: 6px; }
  .dossier-card::-webkit-scrollbar-thumb { background: var(--border-bronze); border-radius: 3px; }

  .drawer-close-pill {
    position: absolute;
    top: 14px;
    right: 18px;
    background: rgba(122, 94, 35, 0.45);
    border: 1px solid var(--gold-bright);
    color: #fff;
    padding: 4px 12px;
    border-radius: var(--radius-sm);
    font-size: 11px;
    font-weight: 700;
    cursor: pointer;
    transition: all 0.2s ease;
    z-index: 10;
  }
  .drawer-close-pill:hover {
    background: var(--gold-bright);
    color: #080c14;
    box-shadow: 0 0 10px rgba(229, 176, 68, 0.5);
  }

  .dossier-head {
    border-bottom: 1.5px solid var(--border-bronze);
    padding-bottom: 12px;
    padding-right: 80px;
  }

  .dossier-tag {
    font-family: var(--font-mono);
    font-size: 11px;
    color: var(--gold-bright);
    letter-spacing: 0.05em;
    font-weight: 700;
    display: inline-block;
    margin-bottom: 4px;
  }

  .dossier-title {
    font-family: var(--font-headline);
    font-size: 20px;
    font-weight: 700;
    color: #fff;
    line-height: 1.3;
    margin-bottom: 6px;
  }

  .dossier-geo {
    display: flex;
    align-items: center;
    gap: 6px;
    font-size: 12px;
    color: var(--gold-primary);
  }

  /* 3D Miniature Diorama Showcase inside Drawer */
  .diorama-preview-wrap {
    width: 100%;
    height: 200px;
    border-radius: var(--radius-md);
    overflow: hidden;
    position: relative;
    border: 1.5px solid var(--border-bronze);
    background: #06090e;
    cursor: pointer;
  }
  .diorama-preview-wrap:hover .diorama-img {
    transform: scale(1.04);
  }
  .diorama-img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
    transition: transform 0.4s ease;
  }

  .diorama-badge-tag {
    position: absolute;
    bottom: 8px;
    left: 10px;
    background: rgba(14, 18, 26, 0.88);
    backdrop-filter: blur(4px);
    border: 1px solid var(--border-bronze-light);
    padding: 3px 8px;
    border-radius: 2px;
    font-size: 11px;
    font-weight: 600;
    color: #fff;
  }

  .diorama-fullscreen-icon {
    position: absolute;
    bottom: 8px;
    right: 10px;
    background: rgba(122, 94, 35, 0.85);
    border: 1px solid var(--gold-bright);
    color: #fff;
    font-size: 11px;
    padding: 3px 8px;
    border-radius: 2px;
    font-weight: 600;
  }

  /* Leader First-Person Voice */
  .leader-box {
    background: rgba(17, 23, 34, 0.85);
    border-left: 3px solid var(--gold-bright);
    border-radius: 0 var(--radius-sm) var(--radius-sm) 0;
    padding: 12px 14px;
    display: flex;
    gap: 12px;
  }
  .leader-stamp {
    width: 32px;
    height: 32px;
    border-radius: 50%;
    background: var(--red-banner);
    border: 1.5px solid var(--gold-bright);
    color: #fff;
    font-family: var(--font-headline);
    font-weight: 700;
    font-size: 16px;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }
  .leader-quote-text {
    font-family: var(--font-headline);
    font-size: 12.5px;
    color: #ded9cc;
    line-height: 1.55;
    font-style: italic;
  }
  .leader-quote-author {
    font-family: var(--font-body);
    font-size: 11px;
    color: var(--gold-primary);
    margin-top: 4px;
    font-style: normal;
  }

  /* 4-Dimensional Core Exam Framework */
  .framework-grid {
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  .exam-section {
    background: rgba(14, 18, 28, 0.7);
    border: 1px solid var(--border-dark);
    border-radius: var(--radius-sm);
    padding: 10px 12px;
  }
  .exam-section-head {
    font-size: 12px;
    font-weight: 700;
    display: flex;
    align-items: center;
    gap: 6px;
    margin-bottom: 6px;
  }
  .exam-section-head.crisis { color: var(--red-bright); }
  .exam-section-head.choice { color: var(--gold-bright); }
  .exam-section-head.cause { color: var(--blue-bright); }
  .exam-section-head.trap { color: #f59e0b; }

  .exam-section-body {
    font-size: 12px;
    color: var(--text-sub);
    line-height: 1.6;
  }
  .exam-section-body strong { color: #fff; font-weight: 700; }
  .exam-section-body mark { background: rgba(229, 176, 68, 0.25); color: var(--gold-bright); padding: 1px 4px; border-radius: 2px; }

  /* Golden Banner */
  .golden-banner {
    background: linear-gradient(90deg, rgba(184, 45, 36, 0.25), rgba(122, 94, 35, 0.25));
    border: 1px solid var(--gold-primary);
    border-radius: var(--radius-sm);
    padding: 12px 14px;
    display: flex;
    gap: 10px;
    align-items: flex-start;
  }
  .golden-banner-text {
    font-family: var(--font-headline);
    font-size: 12.5px;
    font-weight: 700;
    color: var(--gold-bright);
    line-height: 1.5;
  }

  /* Quiz Section */
  .quiz-crucible {
    background: rgba(16, 22, 34, 0.9);
    border: 1.5px solid var(--border-bronze);
    border-radius: var(--radius-md);
    padding: 14px;
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  .quiz-crucible-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
  }
  .quiz-title {
    font-size: 12px;
    font-weight: 700;
    color: var(--gold-bright);
    display: flex;
    align-items: center;
    gap: 6px;
  }
  .badge-stamp {
    font-size: 10.5px;
    padding: 2px 6px;
    border-radius: 2px;
    border: 1px solid var(--border-bronze);
    color: var(--gold-primary);
    background: rgba(122, 94, 35, 0.2);
  }

  .quiz-stem {
    font-size: 12.5px;
    color: #fff;
    line-height: 1.5;
    font-weight: 500;
  }

  .quiz-opts-group {
    display: flex;
    flex-direction: column;
    gap: 6px;
  }
  .quiz-opt-btn {
    text-align: left;
    background: rgba(10, 14, 22, 0.85);
    border: 1px solid var(--border-dark);
    padding: 8px 12px;
    border-radius: var(--radius-sm);
    color: var(--text-sub);
    font-size: 12px;
    cursor: pointer;
    line-height: 1.4;
    transition: all 0.15s;
  }
  .quiz-opt-btn:hover {
    border-color: var(--border-bronze-light);
    color: #fff;
    background: rgba(229, 176, 68, 0.08);
  }
  .quiz-opt-btn.correct {
    background: rgba(46, 125, 79, 0.3) !important;
    border-color: var(--green-bright) !important;
    color: #fff !important;
  }
  .quiz-opt-btn.incorrect {
    background: rgba(184, 45, 36, 0.3) !important;
    border-color: var(--red-bright) !important;
    color: #fff !important;
  }

  .quiz-feedback {
    display: none;
    padding: 8px 10px;
    border-radius: var(--radius-sm);
    font-size: 11.5px;
    line-height: 1.45;
  }
  .quiz-feedback.success {
    display: block;
    background: rgba(46, 125, 79, 0.25);
    border: 1px solid var(--green-bright);
    color: #a3e635;
  }
  .quiz-feedback.danger {
    display: block;
    background: rgba(184, 45, 36, 0.25);
    border: 1px solid var(--red-bright);
    color: #f87171;
  }

  /* Thematic Compendium Modal Drawer */
  .drawer-backdrop {
    position: fixed;
    inset: 0;
    background: rgba(0, 0, 0, 0.78);
    backdrop-filter: blur(10px);
    z-index: 100;
    display: none;
    align-items: center;
    justify-content: center;
  }
  .drawer-backdrop.active {
    display: flex;
  }
  .drawer-panel {
    width: min(920px, 94vw);
    max-height: 86vh;
    background: var(--bg-panel);
    border: 2px solid var(--gold-bright);
    border-radius: var(--radius-lg);
    box-shadow: 0 15px 50px rgba(0, 0, 0, 0.9);
    display: flex;
    flex-direction: column;
    overflow: hidden;
  }
  .drawer-head {
    padding: 14px 20px;
    background: linear-gradient(90deg, #182030, #111622);
    border-bottom: 1.5px solid var(--border-bronze);
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
  .drawer-nav-tabs {
    display: flex;
    background: rgba(10, 14, 22, 0.9);
    border-bottom: 1px solid var(--border-dark);
    padding: 4px 16px 0 16px;
    gap: 6px;
    overflow-x: auto;
  }
  .drawer-tab-btn {
    background: transparent;
    border: none;
    border-bottom: 2px solid transparent;
    padding: 8px 14px;
    color: var(--text-sub);
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
    white-space: nowrap;
  }
  .drawer-tab-btn:hover { color: #fff; }
  .drawer-tab-btn.active {
    color: var(--gold-bright);
    border-bottom-color: var(--gold-bright);
  }
  .drawer-body-wrap {
    flex: 1;
    overflow-y: auto;
    padding: 20px;
    font-size: 13px;
    line-height: 1.6;
    color: var(--text-main);
  }
  .dossier-table {
    width: 100%;
    border-collapse: collapse;
    margin-top: 10px;
  }
  .dossier-table th, .dossier-table td {
    border: 1px solid var(--border-dark);
    padding: 8px 12px;
    font-size: 12px;
  }
  .dossier-table th {
    background: rgba(22, 30, 44, 0.9);
    color: var(--gold-bright);
    font-family: var(--font-headline);
  }
  .dossier-table tr:nth-child(even) {
    background: rgba(255, 255, 255, 0.02);
  }

  /* Toast Notification */
  .toast-box {
    position: fixed;
    bottom: 24px;
    left: 24px;
    background: rgba(14, 18, 28, 0.94);
    backdrop-filter: blur(8px);
    border: 1px solid var(--gold-bright);
    border-radius: var(--radius-sm);
    padding: 8px 14px;
    font-size: 12px;
    color: #fff;
    display: none;
    align-items: center;
    gap: 8px;
    z-index: 120;
    box-shadow: 0 4px 20px rgba(0,0,0,0.8);
  }
"""

print("CSS appended to builder.")

# 4. HTML Body Layout
HTML_BODY = f"""
  <div class="app-viewport">

    <!-- Top Minimalist Tactical Navbar (Matching Reference Image) -->
    <header class="top-header">
      <div class="title-group">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="var(--gold-bright)" stroke-width="2"><circle cx="12" cy="12" r="10"/><polygon points="16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88 16.24 7.76"/></svg>
        <span class="main-title">中国近代史</span>
        <span class="sub-badge">史纲交互全景沙盘</span>
        <span class="sub-tagline">从鸦片战争到新中国成立 · 考研45天提分冲刺</span>
      </div>

      <!-- 3-Act Perspective Switcher -->
      <nav class="act-nav-bar" aria-label="三代领袖时空主线">
        <button id="act-btn-1" class="act-btn active" onclick="switchAct(1)">
          <span>第一幕 · 寻路篇 (1840-1925)</span>
        </button>
        <button id="act-btn-2" class="act-btn" onclick="switchAct(2)">
          <span>第二幕 · 破局篇 (1919-1956) [主干]</span>
        </button>
        <button id="act-btn-3" class="act-btn" onclick="switchAct(3)">
          <span>第三幕 · 开新篇 (1978-1992)</span>
        </button>
      </nav>

      <div class="header-controls">
        <div class="stat-badge">
          <span class="stat-lbl">星火</span>
          <span id="stat-spark" class="stat-val">0 pts</span>
        </div>
        <div class="stat-badge">
          <span class="stat-lbl">攻克</span>
          <span id="stat-cleared" class="stat-val">1 / 14</span>
        </div>
        <button class="btn-action" onclick="focusHistoricCorridor()" title="聚焦中东部核心战役走廊，大幅展开据点间距">
          <span>🔍 聚焦主战场</span>
        </button>
        <button class="btn-action" onclick="viewFullChina()" title="全览中国版图">
          <span>🇨🇳 全国全景</span>
        </button>
        <button class="btn-action btn-gold" onclick="openDrawer('meetings')">
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1-2.5-2.5Z"/><path d="M6 6h10M6 10h10"/></svg>
          <span>专题库</span>
        </button>
      </div>
    </header>

    <!-- Sandtable Map Stage (100% Fullscreen) -->
    <div id="map-viewport" onmousedown="onMapMouseDown(event)" onmousemove="onMapMouseMove(event)" onmouseup="onMapMouseUp(event)" onmouseleave="onMapMouseUp(event)" onwheel="onMapWheel(event)">
      
      <svg id="china-sandtable-svg" class="sandtable-svg" viewBox="0 0 1376 768" preserveAspectRatio="xMidYMid slice">
        <defs>
          <filter id="glow-gold-line" x="-30%" y="-30%" width="160%" height="160%">
            <feGaussianBlur stdDeviation="3.5" result="blur" />
            <feMerge>
              <feMergeNode in="blur" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
          <filter id="glow-red-line" x="-30%" y="-30%" width="160%" height="160%">
            <feGaussianBlur stdDeviation="4" result="blur" />
            <feMerge>
              <feMergeNode in="blur" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
          <linearGradient id="grad-red-flag" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stop-color="#e6392f" />
            <stop offset="100%" stop-color="#8f1d16" />
          </linearGradient>
          <linearGradient id="grad-gold-flag" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stop-color="#ffd466" />
            <stop offset="100%" stop-color="#b37f19" />
          </linearGradient>
          <linearGradient id="grad-cyan-flag" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stop-color="#4893b0" />
            <stop offset="100%" stop-color="#1d4d61" />
          </linearGradient>
        </defs>

        <!-- Transform Layer for Smooth Zoom & Pan -->
        <g id="sandtable-transform-layer" transform="translate(-220, -110) scale(1.35)">
          
          <!-- 3D Realistic Photorealistic Sandtable Base (AI 3D Rendered) -->
          <image href="{b64_sandtable}" x="0" y="0" width="1376" height="768" preserveAspectRatio="xMidYMid slice" opacity="0.96" />

          <!-- Marching Trajectory Lines (Animated) -->
          <path id="route-line-act1" class="march-line-animated" d="" fill="none" stroke="var(--gold-bright)" stroke-width="2.8" filter="url(#glow-gold-line)" opacity="0.9" />
          <path id="route-line-act2" class="march-line-animated" d="" fill="none" stroke="var(--red-bright)" stroke-width="3" filter="url(#glow-red-line)" opacity="0.95" />
          <path id="route-line-act3" class="march-line-animated" d="" fill="none" stroke="var(--blue-bright)" stroke-width="2.8" filter="url(#glow-gold-line)" opacity="0.9" />

          <!-- Dynamic Nodes Layer (Flagpole Pins) -->
          <g id="sandtable-nodes-layer"></g>

          <!-- Antique Compass Rose (Top Left) -->
          <g id="antique-compass" transform="translate(100, 75)" opacity="0.82" pointer-events="none">
            <circle cx="0" cy="0" r="28" fill="none" stroke="var(--border-bronze)" stroke-width="1.2" stroke-dasharray="3 3"/>
            <polygon points="0,-24 4,-4 0,0 -4,-4" fill="var(--gold-bright)" />
            <polygon points="0,24 4,4 0,0 -4,4" fill="var(--gold-dim)" />
            <polygon points="24,0 4,4 0,0 4,-4" fill="var(--gold-dim)" />
            <polygon points="-24,0 -4,4 0,0 -4,-4" fill="var(--gold-dim)" />
            <text x="0" y="-28" text-anchor="middle" fill="var(--gold-bright)" font-size="10" font-family="var(--font-headline)" font-weight="bold">N</text>
          </g>

          <!-- Antique Scale (Bottom Left) -->
          <g id="antique-scale" transform="translate(60, 680)" opacity="0.8" pointer-events="none">
            <line x1="0" y1="0" x2="100" y2="0" stroke="var(--border-bronze-light)" stroke-width="2"/>
            <line x1="0" y1="-4" x2="0" y2="4" stroke="var(--border-bronze-light)" stroke-width="2"/>
            <line x1="50" y1="-3" x2="50" y2="3" stroke="var(--border-bronze-light)" stroke-width="1.5"/>
            <line x1="100" y1="-4" x2="100" y2="4" stroke="var(--border-bronze-light)" stroke-width="2"/>
            <text x="0" y="14" fill="var(--text-sub)" font-size="9" font-family="var(--font-mono)">0</text>
            <text x="50" y="14" fill="var(--text-sub)" font-size="9" font-family="var(--font-mono)">500</text>
            <text x="100" y="14" fill="var(--text-sub)" font-size="9" font-family="var(--font-mono)">1000 公里</text>
          </g>

        </g>
      </svg>
    </div>

    <!-- Floating Left Tool Palette (Matching Reference Image) -->
    <div class="floating-left-palette">
      <div class="side-panel-box">
        <button class="palette-btn active" onclick="setMapViewMode('overview')">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18M9 21V9"/></svg>
          <span>总览沙盘</span>
        </button>
        <button class="palette-btn" onclick="highlightRoute('act1')">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 15s1-1 4-1 5 2 8 2 4-1 4-1V3s-1 1-4 1-5-2-8-2-4 1-4 1z"/><line x1="4" y1="22" x2="4" y2="15"/></svg>
          <span>辛亥寻路</span>
        </button>
        <button class="palette-btn" onclick="highlightRoute('act2')">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>
          <span>长征建国</span>
        </button>
        <button class="palette-btn" onclick="highlightRoute('act3')">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>
          <span>特区春潮</span>
        </button>
        <button class="palette-btn" onclick="focusHistoricCorridor()">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
          <span>聚焦走廊</span>
        </button>
        <button class="palette-btn" onclick="openDrawer('meetings')">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1-2.5-2.5Z"/></svg>
          <span>核心考点</span>
        </button>
      </div>

      <!-- Zoom mini controls -->
      <div class="zoom-controls-strip">
        <button class="zoom-mini-btn" onclick="zoomSandtable(1.2)" title="放大">+</button>
        <button class="zoom-mini-btn" onclick="zoomSandtable(0.8)" title="缩小">−</button>
        <button class="zoom-mini-btn" onclick="focusHistoricCorridor()" title="复位视角">⟲</button>
      </div>
    </div>

    <!-- Floating Right Timeline (Matching Reference Image) -->
    <aside class="floating-right-timeline">
      <div class="timeline-header-row">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="var(--gold-bright)" stroke-width="2"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
        <span>历史时间轴</span>
      </div>
      <div id="timeline-scroll-area" class="timeline-scroll-area">
        <!-- Rendered by JS -->
      </div>
      <div class="timeline-footer-action">
        <button class="btn-explore-trigger" onclick="advanceToNextNode()">
          <span>开始探索 ›</span>
        </button>
      </div>
    </aside>

    <!-- Theater Bottom Floating Dock (Time Scrubber & Checkpoint Strip) -->
    <div class="theater-bottom-dock">
      <div class="time-scrubber-inner">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="var(--gold-bright)" stroke-width="2"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
        <span id="year-display" class="year-val-display">1840</span>
        <input id="year-slider" type="range" min="1840" max="2026" value="1840" class="time-slider-track" oninput="onYearSliderInput(this.value)">
      </div>
      <nav id="checkpoint-ribbon-bar" class="time-pill-strip" aria-label="核心战役据点推进条">
        <!-- Injected by JavaScript -->
      </nav>
      <button class="btn-action" style="padding:4px 8px; font-size:11px;" onclick="focusHistoricCorridor()" title="复位视角">
        复位
      </button>
    </div>

    <!-- Right Commander's Tactical Dossier Drawer (Slide-in) -->
    <article id="dossier-card" class="dossier-card" aria-label="战区历史档案与考研因果解析">
      <button class="drawer-close-pill" onclick="closeDossierDrawer()">收起案卷 ✕</button>
      
      <div class="dossier-head">
        <span id="dossier-step-tag" class="dossier-tag">据点 01 / 14 · 第一幕</span>
        <h3 id="dossier-checkpoint-title" class="dossier-title">虎门销烟与鸦片沉沦</h3>
        <div class="dossier-geo">
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="var(--gold-bright)" stroke-width="2"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/></svg>
          <span id="dossier-checkpoint-geo">广东·虎门/广州 (1840)</span>
        </div>
      </div>

      <!-- 3D Miniature Diorama Showcase inside Drawer -->
      <div class="diorama-preview-wrap" onclick="expandCurrentDioramaModal()" title="点击全屏查看超清3D沙盘微观战术特写">
        <img id="diorama-preview-img" class="diorama-img" src="" alt="3D沙盘放大微缩特写">
        <div class="diorama-badge-tag">
          <span style="color:var(--gold-bright);">●</span>
          <span id="diorama-badge-title">3D微缩战术沙盘</span>
        </div>
        <div class="diorama-fullscreen-icon">
          <span>全屏鉴赏 🔍</span>
        </div>
      </div>

      <!-- Leader Voice Box -->
      <div class="leader-box">
        <div id="leader-stamp-box" class="leader-stamp">孙</div>
        <div class="leader-text-wrap">
          <div id="leader-quote-content" class="leader-quote-text"></div>
          <div id="leader-quote-by" class="leader-quote-author">— 孙中山 (近代民主革命先行者 · 历史回眸)</div>
        </div>
      </div>

      <!-- 4-Dimensional Exam Breakdown -->
      <div class="framework-grid">
        <div class="exam-section">
          <div class="exam-section-head crisis">
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>
            <span>【时代危局 · 历史困厄】</span>
          </div>
          <div id="text-crisis-body" class="exam-section-body"></div>
        </div>

        <div class="exam-section">
          <div class="exam-section-head choice">
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>
            <span>【历史抉择 · 先驱探路】</span>
          </div>
          <div id="text-choice-body" class="exam-section-body"></div>
        </div>

        <div class="exam-section">
          <div class="exam-section-head cause">
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg>
            <span>【成败因果 · 考研核心要穴】</span>
          </div>
          <div id="text-cause-body" class="exam-section-body"></div>
        </div>

        <div class="exam-section">
          <div class="exam-section-head trap">
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>
            <span>【考研命题高频陷阱预警】</span>
          </div>
          <div id="text-trap-body" class="exam-section-body"></div>
        </div>
      </div>

      <!-- Golden Banner -->
      <div class="golden-banner">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="var(--gold-bright)" stroke-width="2" style="flex-shrink:0;"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>
        <span id="golden-quote-text" class="golden-banner-text"></span>
      </div>

      <!-- Quiz Crucible -->
      <div class="quiz-crucible">
        <div class="quiz-crucible-head">
          <div class="quiz-title">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="var(--gold-bright)" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>
            <span>考研历年命题推演与实战破局</span>
          </div>
          <span id="crucible-badge-status" class="badge-stamp">待通关</span>
        </div>

        <p id="quiz-stem-content" class="quiz-stem"></p>
        <div id="quiz-options-group" class="quiz-opts-group"></div>
        <div id="quiz-feedback-box" class="quiz-feedback"></div>

        <div style="margin-top:4px;">
          <button id="btn-advance-node" class="btn-action btn-gold" style="display:none; width:100%; justify-content:center;" onclick="advanceToNextNode()">
            <span>进军下一据点</span>
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="9 18 15 12 9 6"/></svg>
          </button>
        </div>
      </div>
    </article>

    <!-- Thematic Compendium Drawer Modal -->
    <div id="compendium-drawer" class="drawer-backdrop" onclick="closeDrawerOnBackdrop(event)">
      <div class="drawer-panel" onclick="event.stopPropagation()">
        <div class="drawer-head">
          <div style="display:flex; align-items:center; gap:8px;">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="var(--gold-bright)" stroke-width="2"><path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1-2.5-2.5Z"/><path d="M6 6h10M6 10h10"/></svg>
            <h3 style="font-family:var(--font-headline); font-size:16px; color:var(--gold-bright);">《中国近现代史纲要》核心专题速查矩阵</h3>
          </div>
          <button class="btn-action" onclick="closeDrawer()">✕ 关闭</button>
        </div>
        <nav class="drawer-nav-tabs">
          <button id="tab-btn-meetings" class="drawer-tab-btn active" onclick="switchDrawerTab('meetings')">历次重要党史会议</button>
          <button id="tab-btn-land" class="drawer-tab-btn" onclick="switchDrawerTab('land')">土地政策百年演变对照</button>
          <button id="tab-btn-works" class="drawer-tab-btn" onclick="switchDrawerTab('works')">毛泽东经典著作精粹</button>
          <button id="tab-btn-answers" class="drawer-tab-btn" onclick="switchDrawerTab('answers')">两个答案与赶考精神</button>
          <button id="tab-btn-template" class="drawer-tab-btn" onclick="switchDrawerTab('template')">38题大题万能模板</button>
          <button id="tab-btn-trap_concepts" class="drawer-tab-btn" onclick="switchDrawerTab('trap_concepts')">高频易混概念辨析</button>
        </nav>
        <div id="drawer-tab-body" class="drawer-body-wrap"></div>
      </div>
    </div>

    <!-- 4K Fullscreen 3D Diorama Modal -->
    <div id="art-3d-modal" class="drawer-backdrop" onclick="close3DImageModal()">
      <div style="position:relative; max-width:90vw; max-height:88vh; border:2px solid var(--gold-bright); border-radius:6px; overflow:hidden; background:#000;" onclick="event.stopPropagation()">
        <div style="position:absolute; top:12px; left:16px; background:rgba(0,0,0,0.7); backdrop-filter:blur(4px); padding:4px 12px; border-radius:3px; border:1px solid var(--gold-bright); color:#fff; font-size:13px; font-weight:700;">
          <span id="art-modal-title">3D微缩战术沙盘</span>
        </div>
        <button style="position:absolute; top:12px; right:16px; background:rgba(0,0,0,0.7); border:1px solid var(--gold-bright); color:#fff; font-size:12px; padding:4px 10px; border-radius:3px; cursor:pointer;" onclick="close3DImageModal()">✕ 关闭</button>
        <img id="art-modal-img" src="" alt="3D沙盘大图" style="max-width:90vw; max-height:86vh; display:block; object-fit:contain;">
      </div>
    </div>

    <!-- App Toast Box -->
    <div id="app-toast" class="toast-box">
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="var(--gold-bright)" stroke-width="2"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>
      <span id="toast-msg">战报更新！</span>
    </div>

  </div>
"""

print("HTML Body Layout prepared.")

# 5. Full JavaScript Engine
JS_TEXT = f"""
    /* =========================================================================
       APPLICATION DATA & STATE
       ========================================================================= */
    const CHECKPOINTS = {checkpoints_json_str};
    const DRAWER_DATA = {drawer_data_json_str};
    const DIORAMA_DATA = {diorama_json_str};

    let appState = {{
      unlockedList: ['humen'],
      completedList: [],
      currentId: 'humen',
      currentAct: 1,
      sparkScore: 0,
      zoomLevel: 1.35,
      panX: -220,
      panY: -110,
      isDragging: false,
      dragStartX: 0,
      dragStartY: 0,
      quizAnswers: {{}}
    }};

    /* =========================================================================
       INITIALIZATION
       ========================================================================= */
    window.addEventListener('DOMContentLoaded', () => {{
      renderApp();

      // Keyboard ESC closes drawers and modals
      window.addEventListener('keydown', (e) => {{
        if (e.key === 'Escape') {{
          closeDossierDrawer();
          closeDrawer();
          close3DImageModal();
        }}
      }});

      // Click on empty map canvas closes dossier drawer
      const mapViewport = document.getElementById('map-viewport');
      if (mapViewport) {{
        mapViewport.addEventListener('click', (e) => {{
          if (e.target.tagName === 'svg' || e.target.tagName === 'image' || e.target.id === 'china-sandtable-svg') {{
            closeDossierDrawer();
          }}
        }});
      }}
    }});

    function renderApp() {{
      renderActTabs();
      renderStats();
      renderTimeline();
      renderSandtableMap();
      renderNodeRibbon();
      applyMapTransform();
    }}

    function renderStats() {{
      const statSpark = document.getElementById('stat-spark');
      const statCleared = document.getElementById('stat-cleared');
      if (statSpark) statSpark.textContent = `${{appState.sparkScore}} pts`;
      if (statCleared) statCleared.textContent = `${{appState.completedList.length + 1}} / ${{CHECKPOINTS.length}}`;
    }}

    function renderActTabs() {{
      [1, 2, 3].forEach(actNum => {{
        const btn = document.getElementById(`act-btn-${{actNum}}`);
        if (btn) {{
          if (appState.currentAct === actNum) {{
            btn.classList.add('active');
          }} else {{
            btn.classList.remove('active');
          }}
        }}
      }});
    }}

    /* =========================================================================
       MAP PAN & ZOOM ENGINE
       ========================================================================= */
    function applyMapTransform(smooth = false) {{
      const layer = document.getElementById('sandtable-transform-layer');
      if (!layer) return;
      if (smooth) {{
        layer.style.transition = 'transform 0.45s cubic-bezier(0.16, 1, 0.3, 1)';
        setTimeout(() => {{ if (layer) layer.style.transition = 'none'; }}, 460);
      }} else {{
        layer.style.transition = 'none';
      }}
      layer.setAttribute('transform', `translate(${{appState.panX}}, ${{appState.panY}}) scale(${{appState.zoomLevel}})`);
    }}

    function focusHistoricCorridor() {{
      appState.panX = -220;
      appState.panY = -110;
      appState.zoomLevel = 1.35;
      applyMapTransform(true);
      showToast('已聚焦中东部历史战役走廊');
    }}

    function viewFullChina() {{
      appState.panX = 0;
      appState.panY = 0;
      appState.zoomLevel = 1.0;
      applyMapTransform(true);
      showToast('已切换至全国宏观全景视角');
    }}

    function zoomSandtable(factor) {{
      const newZoom = Math.min(Math.max(appState.zoomLevel * factor, 0.8), 2.8);
      // Zoom centered on canvas
      const cx = 688;
      const cy = 384;
      appState.panX = cx - (cx - appState.panX) * (newZoom / appState.zoomLevel);
      appState.panY = cy - (cy - appState.panY) * (newZoom / appState.zoomLevel);
      appState.zoomLevel = newZoom;
      applyMapTransform(true);
    }}

    function onMapMouseDown(e) {{
      if (e.button !== 0) return; // Only left mouse button
      appState.isDragging = true;
      appState.dragStartX = e.clientX;
      appState.dragStartY = e.clientY;
    }}

    function onMapMouseMove(e) {{
      if (!appState.isDragging) return;
      const dx = e.clientX - appState.dragStartX;
      const dy = e.clientY - appState.dragStartY;
      appState.panX += dx;
      appState.panY += dy;
      appState.dragStartX = e.clientX;
      appState.dragStartY = e.clientY;
      applyMapTransform(false);
    }}

    function onMapMouseUp() {{
      appState.isDragging = false;
    }}

    function onMapWheel(e) {{
      e.preventDefault();
      const rect = document.getElementById('map-viewport').getBoundingClientRect();
      const mx = e.clientX - rect.left;
      const my = e.clientY - rect.top;
      
      const factor = e.deltaY < 0 ? 1.12 : 0.89;
      const newZoom = Math.min(Math.max(appState.zoomLevel * factor, 0.8), 2.8);
      
      appState.panX = mx - (mx - appState.panX) * (newZoom / appState.zoomLevel);
      appState.panY = my - (my - appState.panY) * (newZoom / appState.zoomLevel);
      appState.zoomLevel = newZoom;
      applyMapTransform(false);
    }}

    /* =========================================================================
       RIGHT TIMELINE RENDERING (Matching Reference Image)
       ========================================================================= */
    function renderTimeline() {{
      const container = document.getElementById('timeline-scroll-area');
      if (!container) return;

      container.innerHTML = CHECKPOINTS.map((cp, idx) => {{
        const isActive = cp.id === appState.currentId;
        const isUnlocked = appState.unlockedList.includes(cp.id);
        const isCompleted = appState.completedList.includes(cp.id);

        return `
          <div class="timeline-item-row ${{isActive ? 'active' : ''}}" onclick="selectNode('${{cp.id}}')" title="${{cp.name}} (${{cp.city}})">
            <span class="timeline-dot" style="${{isCompleted ? 'background:var(--green-bright); border-color:var(--green-bright);' : ''}}"></span>
            <span class="timeline-year">${{cp.year}}</span>
            <span class="timeline-name">${{cp.tag || cp.name}}</span>
          </div>
        `;
      }}).join('');
    }}

    /* =========================================================================
       MAP NODES & MARCHING ROUTES (Curved lines & Pure Flagpole Pins)
       ========================================================================= */
    function buildSmoothPath(points) {{
      if (!points || points.length < 2) return '';
      let d = `M ${{points[0].x}},${{points[0].y}}`;
      for (let i = 0; i < points.length - 1; i++) {{
        const p0 = points[i];
        const p1 = points[i + 1];
        // Curve along mountains and river valleys
        const midX = (p0.x + p1.x) / 2 - (p1.y - p0.y) * 0.12;
        const midY = (p0.y + p1.y) / 2 + (p1.x - p0.x) * 0.12;
        d += ` Q ${{midX}},${{midY}} ${{p1.x}},${{p1.y}}`;
      }}
      return d;
    }}

    function renderSandtableMap() {{
      const nodesLayer = document.getElementById('sandtable-nodes-layer');
      if (!nodesLayer) return;

      // 1. Draw smooth marching routes
      const act1Points = [];
      const act2Points = [];
      const act3Points = [];

      CHECKPOINTS.forEach(cp => {{
        if (cp.act === 1) act1Points.push({{ x: cp.x, y: cp.y }});
        if (cp.act === 2) act2Points.push({{ x: cp.x, y: cp.y }});
        if (cp.act === 3) act3Points.push({{ x: cp.x, y: cp.y }});
      }});

      const line1 = document.getElementById('route-line-act1');
      const line2 = document.getElementById('route-line-act2');
      const line3 = document.getElementById('route-line-act3');
      if (line1) line1.setAttribute('d', buildSmoothPath(act1Points));
      if (line2) line2.setAttribute('d', buildSmoothPath(act2Points));
      if (line3) line3.setAttribute('d', buildSmoothPath(act3Points));

      // 2. Render Checkpoint Flagpole Pins (Zero Black Circles!)
      nodesLayer.innerHTML = CHECKPOINTS.map((cp, idx) => {{
        const isActive = cp.id === appState.currentId;
        const isUnlocked = appState.unlockedList.includes(cp.id);
        const isCompleted = appState.completedList.includes(cp.id);

        const flagGrad = cp.act === 1 ? 'url(#grad-gold-flag)' : (cp.act === 2 ? 'url(#grad-red-flag)' : 'url(#grad-cyan-flag)');
        const flagColor = isCompleted ? '#43a86d' : (cp.act === 2 ? '#e6392f' : '#ffd466');

        return `
          <g id="pin-node-${{cp.id}}" class="tactical-flag-pin ${{isActive ? 'active' : ''}}"
             transform="translate(${{cp.x}}, ${{cp.y}})" onclick="selectNode('${{cp.id}}')">
            
            <!-- Ground Soft Shadow -->
            <ellipse cx="0" cy="2" rx="10" ry="3.5" fill="rgba(0,0,0,0.55)" />

            <!-- Slender Brass Flagpole -->
            <line x1="0" y1="2" x2="0" y2="-32" stroke="url(#grad-gold-flag)" stroke-width="2.2" stroke-linecap="round" />
            
            <!-- Top Golden Finial -->
            <circle cx="0" cy="-33" r="2.5" fill="#ffd466" stroke="#8a6d3b" stroke-width="0.8" />

            <!-- Fluttering Tactical Pennant Flag -->
            <polygon points="0,-32 20,-24 0,-16" fill="${{flagGrad}}" stroke="#ffd466" stroke-width="1.2" />
            <!-- Star on Flag -->
            <polygon points="5,-24 6.5,-22 9,-22 7,-20.5 7.8,-18 5.8,-19.5 3.8,-18 4.6,-20.5 2.6,-22 5.1,-22" fill="#fff" opacity="0.9" />

            <!-- Compact Translucent Battle Tag -->
            <g transform="translate(10, -42)">
              <rect x="0" y="0" width="${{cp.name.length * 13 + 36}}" height="22" rx="3.5"
                    fill="rgba(14, 18, 26, 0.92)" stroke="${{isActive ? 'var(--gold-bright)' : 'var(--border-bronze)'}}"
                    stroke-width="${{isActive ? '1.8' : '1'}}" filter="drop-shadow(0 2px 6px rgba(0,0,0,0.7))" />
              <text x="6" y="15" fill="var(--gold-bright)" font-size="11" font-family="var(--font-mono)" font-weight="bold">(${{cp.num}})</text>
              <text x="32" y="15" fill="#fff" font-size="11" font-family="var(--font-body)" font-weight="600">${{cp.tag || cp.name}}</text>
            </g>

          </g>
        `;
      }}).join('');
    }}

    /* =========================================================================
       BOTTOM STRIP & TIME SCRUBBER
       ========================================================================= */
    function renderNodeRibbon() {{
      const ribbon = document.getElementById('checkpoint-ribbon-bar');
      if (!ribbon) return;

      ribbon.innerHTML = CHECKPOINTS.map((cp) => {{
        const isActive = cp.id === appState.currentId;
        return `
          <button class="time-pill-btn ${{isActive ? 'active' : ''}}" onclick="selectNode('${{cp.id}}')">
            ${{cp.num}} ${{cp.tag || cp.name}}
          </button>
        `;
      }}).join('');
    }}

    function onYearSliderInput(val) {{
      const yearDisplay = document.getElementById('year-display');
      if (yearDisplay) yearDisplay.textContent = val;

      const closest = CHECKPOINTS.reduce((prev, curr) => {{
        return (Math.abs(curr.year - val) < Math.abs(prev.year - val) ? curr : prev);
      }});

      if (closest && closest.id !== appState.currentId) {{
        selectNode(closest.id);
      }}
    }}

    /* =========================================================================
       NODE SELECTION & COMMANDER'S DOSSIER DRAWER
       ========================================================================= */
    function selectNode(id) {{
      const cp = CHECKPOINTS.find(c => c.id === id);
      if (!cp) return;

      appState.currentId = id;
      appState.currentAct = cp.act;

      // Update Year Scrubber
      const yearSlider = document.getElementById('year-slider');
      const yearDisplay = document.getElementById('year-display');
      if (yearSlider) yearSlider.value = cp.year;
      if (yearDisplay) yearDisplay.textContent = cp.year;

      // Render Active States
      renderActTabs();
      renderTimeline();
      renderSandtableMap();
      renderNodeRibbon();

      // Smoothly fly camera to center this node (accounting for right drawer offset)
      const targetPanX = 520 - cp.x * appState.zoomLevel;
      const targetPanY = 384 - cp.y * appState.zoomLevel;
      appState.panX = targetPanX;
      appState.panY = targetPanY;
      applyMapTransform(true);

      // Render & Slide Open Dossier Drawer
      renderDossierCard(cp);
    }}

    function renderDossierCard(cp) {{
      const drawer = document.getElementById('dossier-card');
      if (!drawer) return;

      // 1. Title & Head
      document.getElementById('dossier-step-tag').textContent = `据点 ${{cp.num}} / ${{CHECKPOINTS.length}} · 第 ${{cp.act}} 幕`;
      document.getElementById('dossier-checkpoint-title').textContent = cp.name;
      document.getElementById('dossier-checkpoint-geo').textContent = `${{cp.city}} (${{cp.year}})`;

      // 2. 3D Miniature Diorama Preview Image
      const previewImg = document.getElementById('diorama-preview-img');
      const previewTag = document.getElementById('diorama-badge-title');
      if (previewImg && DIORAMA_DATA[cp.id]) {{
        previewImg.src = DIORAMA_DATA[cp.id];
      }}
      if (previewTag) {{
        previewTag.textContent = `${{cp.name}} · 3D战术沙盘微缩特写`;
      }}

      // 3. Leader Monologue
      const stampBox = document.getElementById('leader-stamp-box');
      const quoteText = document.getElementById('leader-quote-content');
      const quoteBy = document.getElementById('leader-quote-by');
      if (stampBox) stampBox.textContent = cp.stamp || '领';
      if (quoteText) quoteText.textContent = cp.voice || '';
      if (quoteBy) quoteBy.textContent = `— ${{cp.leader}} (${{cp.role}})`;

      // 4. 4-Dimensional Core Exam Breakdown
      document.getElementById('text-crisis-body').innerHTML = cp.crisis || '';
      document.getElementById('text-choice-body').innerHTML = cp.choice || '';
      document.getElementById('text-cause-body').innerHTML = cp.cause || '';
      document.getElementById('text-trap-body').innerHTML = cp.trap || '';

      // 5. Golden Banner
      document.getElementById('golden-quote-text').textContent = cp.quote || '';

      // 6. Quiz Crucible
      renderQuiz(cp);

      // Slide In Drawer!
      drawer.classList.add('active');
    }}

    function closeDossierDrawer() {{
      const drawer = document.getElementById('dossier-card');
      if (drawer) {{
        drawer.classList.remove('active');
      }}
    }}

    /* =========================================================================
       QUIZ CRUCIBLE ENGINE
       ========================================================================= */
    function renderQuiz(cp) {{
      const stemEl = document.getElementById('quiz-stem-content');
      const optsGroup = document.getElementById('quiz-options-group');
      const feedbackBox = document.getElementById('quiz-feedback-box');
      const advanceBtn = document.getElementById('btn-advance-node');
      const statusBadge = document.getElementById('crucible-badge-status');

      if (!stemEl || !optsGroup) return;

      feedbackBox.className = 'quiz-feedback';
      feedbackBox.style.display = 'none';
      if (advanceBtn) advanceBtn.style.display = 'none';

      if (!cp.quiz) {{
        stemEl.textContent = '本战役核心考点已全盘攻克！';
        optsGroup.innerHTML = '';
        if (statusBadge) statusBadge.textContent = '已通关';
        return;
      }}

      stemEl.textContent = cp.quiz.stem;
      const isCompleted = appState.completedList.includes(cp.id);
      if (statusBadge) {{
        statusBadge.textContent = isCompleted ? '已攻克' : '待通关';
        statusBadge.style.color = isCompleted ? 'var(--green-bright)' : 'var(--gold-bright)';
      }}

      optsGroup.innerHTML = cp.quiz.options.map((opt, idx) => {{
        return `
          <button class="quiz-opt-btn" onclick="handleAnswerChoice(${{idx}})">
            ${{opt.text}}
          </button>
        `;
      }}).join('');
    }}

    function handleAnswerChoice(optIdx) {{
      const cp = CHECKPOINTS.find(c => c.id === appState.currentId);
      if (!cp || !cp.quiz) return;

      const optsGroup = document.getElementById('quiz-options-group');
      const feedbackBox = document.getElementById('quiz-feedback-box');
      const advanceBtn = document.getElementById('btn-advance-node');
      const statusBadge = document.getElementById('crucible-badge-status');
      const btns = optsGroup.querySelectorAll('.quiz-opt-btn');

      const selectedOpt = cp.quiz.options[optIdx];
      const isCorrect = selectedOpt.correct === true;

      btns.forEach((btn, idx) => {{
        btn.disabled = true;
        if (cp.quiz.options[idx].correct) {{
          btn.classList.add('correct');
        }} else if (idx === optIdx) {{
          btn.classList.add('incorrect');
        }}
      }});

      if (isCorrect) {{
        feedbackBox.className = 'quiz-feedback success';
        feedbackBox.textContent = `★ 回答正确！${{cp.quiz.explanation}}`;
        if (advanceBtn) advanceBtn.style.display = 'flex';
        if (statusBadge) {{
          statusBadge.textContent = '已攻克';
          statusBadge.style.color = 'var(--green-bright)';
        }}

        if (!appState.completedList.includes(cp.id)) {{
          appState.completedList.push(cp.id);
          appState.sparkScore += 100;
          renderStats();
          renderTimeline();
          renderSandtableMap();
          showToast('★ 战役攻克！革命星火 +100 pts');
        }}
      }} else {{
        feedbackBox.className = 'quiz-feedback danger';
        feedbackBox.textContent = `✕ 存在偏差。${{cp.quiz.explanation}}`;
        setTimeout(() => {{
          btns.forEach(btn => {{ btn.disabled = false; btn.className = 'quiz-opt-btn'; }});
        }}, 1800);
      }}
    }}

    function advanceToNextNode() {{
      const currentIndex = CHECKPOINTS.findIndex(c => c.id === appState.currentId);
      const nextIndex = (currentIndex + 1) % CHECKPOINTS.length;
      const nextCp = CHECKPOINTS[nextIndex];
      if (nextCp) {{
        if (!appState.unlockedList.includes(nextCp.id)) {{
          appState.unlockedList.push(nextCp.id);
        }}
        selectNode(nextCp.id);
        showToast(`进军战区：${{nextCp.name}}`);
      }}
    }}

    /* =========================================================================
       ACT SWITCHER & ROUTE HIGHLIGHT
       ========================================================================= */
    function switchAct(actNum) {{
      appState.currentAct = actNum;
      renderActTabs();

      const firstCp = CHECKPOINTS.find(c => c.act === actNum);
      if (firstCp) {{
        selectNode(firstCp.id);
      }}
      highlightRoute(`act${{actNum}}`);
    }}

    function highlightRoute(actKey) {{
      const line1 = document.getElementById('route-line-act1');
      const line2 = document.getElementById('route-line-act2');
      const line3 = document.getElementById('route-line-act3');
      if (line1) line1.style.opacity = (actKey === 'act1' || actKey === 'all') ? '1' : '0.2';
      if (line2) line2.style.opacity = (actKey === 'act2' || actKey === 'all') ? '1' : '0.2';
      if (line3) line3.style.opacity = (actKey === 'act3' || actKey === 'all') ? '1' : '0.2';
    }}

    function setMapViewMode(mode) {{
      if (mode === 'overview') {{
        highlightRoute('all');
        focusHistoricCorridor();
      }}
    }}

    /* =========================================================================
       MODALS & THEMATIC COMPENDIUM
       ========================================================================= */
    function expandCurrentDioramaModal() {{
      const cp = CHECKPOINTS.find(c => c.id === appState.currentId);
      if (!cp || !DIORAMA_DATA[cp.id]) return;
      open3DImageModal(DIORAMA_DATA[cp.id], `${{cp.name}} (${{cp.city}}) · 3D写实沙盘微观战术特写`);
    }}

    function open3DImageModal(src, title) {{
      const modal = document.getElementById('art-3d-modal');
      const img = document.getElementById('art-modal-img');
      const titleEl = document.getElementById('art-modal-title');
      if (img) img.src = src;
      if (titleEl) titleEl.textContent = title || '3D微缩战术特写';
      if (modal) modal.classList.add('active');
    }}

    function close3DImageModal() {{
      const modal = document.getElementById('art-3d-modal');
      if (modal) modal.classList.remove('active');
    }}

    function openDrawer(tabKey = 'meetings') {{
      const drawer = document.getElementById('compendium-drawer');
      if (drawer) {{
        drawer.classList.add('active');
        switchDrawerTab(tabKey);
      }}
    }}

    function closeDrawer() {{
      const drawer = document.getElementById('compendium-drawer');
      if (drawer) drawer.classList.remove('active');
    }}

    function closeDrawerOnBackdrop(e) {{
      if (e.target.id === 'compendium-drawer') closeDrawer();
    }}

    function switchDrawerTab(tabKey) {{
      const tabs = ['meetings', 'land', 'works', 'answers', 'template', 'trap_concepts'];
      tabs.forEach(t => {{
        const btn = document.getElementById(`tab-btn-${{t}}`);
        if (btn) {{
          if (t === tabKey) btn.classList.add('active');
          else btn.classList.remove('active');
        }}
      }});

      const bodyEl = document.getElementById('drawer-tab-body');
      if (bodyEl && DRAWER_DATA[tabKey]) {{
        bodyEl.innerHTML = DRAWER_DATA[tabKey];
      }}
    }}

    function showToast(msg) {{
      const toast = document.getElementById('app-toast');
      const toastMsg = document.getElementById('toast-msg');
      if (!toast || !toastMsg) return;
      toastMsg.textContent = msg;
      toast.style.display = 'flex';
      setTimeout(() => {{
        toast.style.display = 'none';
      }}, 2600);
    }}
"""

# 6. Assemble Full Final HTML
output_path = '考研史纲全景交互沙盘.html'
print(f"Writing to {output_path}...")
with open(output_path, 'w', encoding='utf-8') as f:
    f.write('<!DOCTYPE html>\n<html lang="zh-CN">\n<head>\n  <meta charset="UTF-8">\n  <meta name="viewport" content="width=device-width, initial-scale=1.0">\n  <title>《中国近现代史纲要》交互式全景时空沙盘与人物闯关记忆系统</title>\n  <style>\n')
    f.write(CSS_TEXT)
    f.write('\n  </style>\n</head>\n<body class="theme-military">\n')
    f.write(HTML_BODY)
    f.write('\n  <script>\n')
    f.write(JS_TEXT)
    f.write('\n  </script>\n</body>\n</html>\n')

import os
print(f"Successfully generated {output_path}!")
print(f"File size: {os.path.getsize(output_path):,} bytes")
