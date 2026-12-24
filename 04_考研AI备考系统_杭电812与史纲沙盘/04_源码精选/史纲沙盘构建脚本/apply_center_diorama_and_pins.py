# coding: utf-8
import os
import re
import base64
import json

print("Starting complete overhaul of 3D Diorama display...")

# 1. Load the 9 diorama images as Base64
diorama_mapping = {
    "humen": "diorama_humen.jpg",
    "nanjing_early": "diorama_humen.jpg",
    "wuchang_1911": "diorama_wuchang.jpg",
    "guangzhou_coop": "diorama_humen.jpg",
    "beijing_1921": "diorama_redboat.jpg",
    "hankou_wenjiashi": "diorama_wuchang.jpg",
    "jinggangshan": "diorama_jinggangshan.jpg",
    "zunyi_1935": "diorama_zunyi.jpg",
    "yanan_1937": "diorama_yanan.jpg",
    "xibaipo_1949": "diorama_xibaipo.jpg",
    "beijing_1949_1956": "diorama_beijing.jpg",
    "beijing_1978": "diorama_beijing.jpg",
    "shenzhen_1992": "diorama_shenzhen.jpg",
    "beijing_new_era": "diorama_beijing.jpg"
}

diorama_b64 = {}
for cp_id, fname in diorama_mapping.items():
    if os.path.exists(fname):
        with open(fname, "rb") as f:
            diorama_b64[cp_id] = f"data:image/jpeg;base64,{base64.b64encode(f.read()).decode('utf-8')}"
    else:
        print(f"File missing: {fname}")

print(f"Base64 encoded {len(diorama_b64)} dioramas.")

html_path = "考研史纲全景交互沙盘.html"
with open(html_path, "r", encoding="utf-8") as f:
    html = f.read()

# 2. Fix the CSS issue in :root (move out realistic-3d-active rules)
clean_root_css = """
    /* Military Dark Sandtable Palette */
    --bg-base: #0b0e14;
    --bg-panel: #131722;
    --bg-panel-elevated: #1a202e;
    --bg-panel-trans: rgba(19, 23, 34, 0.94);
    --border-bronze: #8a6d3b;
    --border-bronze-light: #c59b27;
    --border-dark: #222938;
    --text-main: #e6e2d8;
    --text-sub: #9e988a;
    --text-muted: #6b665c;
    --gold-primary: #e5b044;
    --gold-bright: #ffd466;
    --gold-dim: #7a5e23;
    --red-banner: #b82d24;
    --red-bright: #e6392f;
    --blue-sub: #2d6175;
    --blue-bright: #4893b0;
    --green-suc: #2e7d4f;
    --green-bright: #43a86d;

    /* Map Terrain Palette */
    --map-sea: #0e1624;
    --map-sea-grid: #182233;
    --map-land: #1c2331;
    --map-land-border: #3d4a63;
    --map-relief-high: #2c364c;
    --map-snow: #7a8fa6;
    --map-river-gold: #cfa14b;
    --map-river-blue: #3b748e;

    /* Font Families */
    --font-headline: "Songti SC", "STSong", "Noto Serif CJK SC", "Source Han Serif SC", "SimSun", Georgia, serif;
    --font-body: -apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", "WenQuanYi Micro Hei", sans-serif;
    --font-mono: "SF Mono", "Geist Mono", "Menlo", "Courier New", monospace;

    --radius-sm: 3px;
    --radius-md: 6px;
    --radius-lg: 10px;
    --shadow-deep: 0 8px 30px rgba(0, 0, 0, 0.6);
    --shadow-gold: 0 0 15px rgba(229, 176, 68, 0.25);
  }

  /* When in 3D Realistic View, hide duplicate flat vector rivers and land outline */
  body.realistic-3d-active #landmass-base,
  body.realistic-3d-active #terrain-relief-group,
  body.realistic-3d-active #river-yellow-flow,
  body.realistic-3d-active #river-yangtze-flow {
    display: none !important;
  }
"""

# Replace the messy :root section
pattern_root = r':root\s*\{[\s\S]*?--shadow-gold:[^;]*;\s*\}'
if re.search(pattern_root, html):
    html = re.sub(pattern_root, ':root {\n' + clean_root_css, html, count=1)
    print("Cleaned up CSS :root.")

# 3. Add styling for Map Center Floating Diorama HUD & 3D Miniature Landmark Pins
hud_css = """
  /* Center Map Floating 3D Diorama HUD Popover */
  .center-diorama-hud {
    position: absolute;
    top: 14px;
    left: 50%;
    transform: translateX(-50%);
    width: min(520px, 90%);
    background: rgba(14, 18, 26, 0.94);
    backdrop-filter: blur(10px);
    border: 2px solid var(--gold-bright);
    border-radius: var(--radius-md);
    box-shadow: 0 10px 40px rgba(0, 0, 0, 0.8), 0 0 25px rgba(229, 176, 68, 0.35);
    z-index: 40;
    display: flex;
    flex-direction: column;
    overflow: hidden;
    animation: popInHud 0.3s cubic-bezier(0.16, 1, 0.3, 1);
    transition: all 0.3s ease;
  }

  @keyframes popInHud {
    from { opacity: 0; transform: translateX(-50%) translateY(-20px) scale(0.95); }
    to { opacity: 1; transform: translateX(-50%) translateY(0) scale(1); }
  }

  .hud-header {
    padding: 8px 14px;
    background: linear-gradient(90deg, #1f2738, #131722);
    border-bottom: 1.5px solid var(--border-bronze);
    display: flex;
    justify-content: space-between;
    align-items: center;
  }

  .hud-title-wrap {
    display: flex;
    align-items: center;
    gap: 8px;
  }

  .hud-title {
    font-family: var(--font-headline);
    font-size: 14px;
    font-weight: 700;
    color: var(--gold-bright);
  }

  .hud-body {
    position: relative;
    height: 220px;
    background: #06090e;
    overflow: hidden;
    cursor: pointer;
  }

  .hud-img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
    transition: transform 0.4s ease;
  }

  .hud-body:hover .hud-img {
    transform: scale(1.04);
  }

  .hud-tag-banner {
    position: absolute;
    bottom: 8px;
    left: 10px;
    background: rgba(14, 18, 26, 0.88);
    backdrop-filter: blur(4px);
    border: 1px solid var(--border-bronze-light);
    padding: 3px 10px;
    border-radius: 2px;
    font-size: 11px;
    font-weight: 600;
    color: #fff;
    display: flex;
    align-items: center;
    gap: 6px;
  }

  .hud-fullscreen-btn {
    position: absolute;
    bottom: 8px;
    right: 10px;
    background: rgba(122, 94, 35, 0.85);
    border: 1px solid var(--gold-bright);
    color: #fff;
    font-size: 11px;
    font-weight: 600;
    padding: 4px 10px;
    border-radius: 2px;
    cursor: pointer;
    display: flex;
    align-items: center;
    gap: 5px;
    transition: background 0.15s;
  }

  .hud-fullscreen-btn:hover {
    background: var(--gold-bright);
    color: #000;
  }

  /* 3D Landmark Pin on Map */
  .landmark-badge-pin {
    cursor: pointer;
    transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1);
  }

  .landmark-badge-pin:hover {
    transform: scale(1.22);
    filter: drop-shadow(0 0 10px rgba(229, 176, 68, 0.9));
  }

  .landmark-badge-pin.active {
    filter: drop-shadow(0 0 14px var(--gold-bright));
  }
"""

if '/* Map Terrain Palette */' in html:
    html = html.replace('/* Map Terrain Palette */', hud_css + '\n  /* Map Terrain Palette */')
    print("Injected HUD and Landmark Pin CSS.")

# 4. Insert the Center HUD markup inside #map-viewport
center_hud_markup = """
          <!-- Center Map Floating 3D Diorama HUD (Active Checkpoint Miniature Zoom Showcase) -->
          <div id="map-center-diorama-hud" class="center-diorama-hud">
            <div class="hud-header">
              <div class="hud-title-wrap">
                <span class="badge-stamp" style="font-size:10px; padding:1px 5px; background:var(--gold-dim); color:#ffd466;">3D微缩沙盘特写</span>
                <span id="hud-checkpoint-title" class="hud-title">陕西·延安 (1937-1945) · 宝塔烽火与思想立魂</span>
              </div>
              <div style="display:flex; align-items:center; gap:6px;">
                <button class="btn-action" style="padding:2px 8px; font-size:11px;" onclick="expandCurrentDioramaModal()" title="全屏超清巨幕鉴赏">
                  🔍 巨幕
                </button>
                <button class="btn-action" style="padding:2px 6px; font-size:11px;" onclick="toggleCenterHud(false)" title="收起此特写视窗">
                  ✕
                </button>
              </div>
            </div>
            <div class="hud-body" onclick="expandCurrentDioramaModal()" title="点击全屏查看超清3D沙盘微观战术特写">
              <img id="hud-diorama-img" class="hud-img" src="" alt="3D沙盘放大微缩特写">
              <div class="hud-tag-banner">
                <span style="color:var(--gold-bright);">●</span>
                <span id="hud-landmark-desc">延安宝塔山与杨家岭窑洞微观战术沙盘</span>
              </div>
              <div class="hud-fullscreen-btn">
                <span>点击全屏展厅</span>
                <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="15 3 21 3 21 9"/><polyline points="9 21 3 21 3 15"/><line x1="21" y1="3" x2="14" y2="10"/><line x1="3" y1="21" x2="10" y2="14"/></svg>
              </div>
            </div>
          </div>
"""

if '<div class="map-nav-panel">' in html and 'map-center-diorama-hud' not in html:
    html = html.replace('<div class="map-nav-panel">', center_hud_markup + '\n          <div class="map-nav-panel">')
    print("Injected Center Map HUD into #map-viewport.")

# 5. Define Landmark Icons in SVG <defs> so each node has a real 3D building icon
landmark_defs = """
              <!-- 3D Landmark Icons for Each Node Pin -->
              <!-- 1. Pagoda (延安宝塔) -->
              <g id="badge-icon-yanan">
                <circle cx="0" cy="0" r="16" fill="#1f2738" stroke="#ffd466" stroke-width="1.8" />
                <polygon points="0,-12 -4,-7 4,-7" fill="#cfa14b" />
                <polygon points="0,-7 -5,-3 5,-3" fill="#a87f32" />
                <polygon points="0,-3 -6,2 6,2" fill="#cfa14b" />
                <rect x="-3" y="2" width="6" height="5" fill="#7a5e23" />
                <line x1="0" y1="-14" x2="0" y2="-12" stroke="#ffd466" stroke-width="1.5" />
              </g>

              <!-- 2. Tiananmen (北京天安门) -->
              <g id="badge-icon-beijing">
                <circle cx="0" cy="0" r="16" fill="#1f2738" stroke="#ffd466" stroke-width="1.8" />
                <polygon points="-8,-6 0,-11 8,-6" fill="#ffd466" />
                <rect x="-7" y="-6" width="14" height="4" fill="#b82d24" />
                <rect x="-9" y="-2" width="18" height="9" fill="#8c231b" />
                <path d="M-3,7 Q-3,3 0,3 Q3,3 3,7 Z" fill="#ffd466" />
              </g>

              <!-- 3. Zunyi (遵义会议洋楼) -->
              <g id="badge-icon-zunyi">
                <circle cx="0" cy="0" r="16" fill="#1f2738" stroke="#ffd466" stroke-width="1.8" />
                <rect x="-9" y="-8" width="18" height="15" fill="#4a5568" stroke="#cbd5e1" stroke-width="0.8" />
                <polygon points="-11,-8 0,-13 11,-8" fill="#1e293b" />
                <line x1="-9" y1="0" x2="9" y2="0" stroke="#ffd466" stroke-width="1" />
                <rect x="-3" y="2" width="6" height="5" fill="#b82d24" />
              </g>

              <!-- 4. Red Boat (嘉兴南湖红船) -->
              <g id="badge-icon-redboat">
                <circle cx="0" cy="0" r="16" fill="#1f2738" stroke="#ffd466" stroke-width="1.8" />
                <path d="M-9,2 Q0,2 8,2 L10,-1 L-7,-1 Z" fill="#7a5e23" />
                <rect x="-4" y="-5" width="8" height="4" fill="#b82d24" />
                <line x1="0" y1="-5" x2="0" y2="-11" stroke="#ffd466" stroke-width="1.2" />
              </g>

              <!-- 5. Wuchang (武昌起义红楼) -->
              <g id="badge-icon-wuchang">
                <circle cx="0" cy="0" r="16" fill="#1f2738" stroke="#ffd466" stroke-width="1.8" />
                <rect x="-8" y="-6" width="16" height="13" fill="#b82d24" />
                <polygon points="-10,-6 0,-11 10,-6" fill="#7a2019" />
                <rect x="-2" y="-12" width="4" height="4" fill="#ffd466" />
              </g>

              <!-- 6. Jinggangshan (井冈山八角楼与火炬) -->
              <g id="badge-icon-jinggangshan">
                <circle cx="0" cy="0" r="16" fill="#1f2738" stroke="#ffd466" stroke-width="1.8" />
                <polygon points="0,-12 6,-6 4,4 -4,4 -6,-6" fill="#2e7d4f" />
                <polygon points="0,-10 3,-4 0,0 -3,-4" fill="#ffd466" />
              </g>

              <!-- 7. Humen (虎门大炮与战舰) -->
              <g id="badge-icon-humen">
                <circle cx="0" cy="0" r="16" fill="#1f2738" stroke="#ffd466" stroke-width="1.8" />
                <path d="M-8,5 L8,5 L6,0 L-6,0 Z" fill="#334155" />
                <line x1="-5" y1="2" x2="7" y2="-7" stroke="#ffd466" stroke-width="2.5" stroke-linecap="round" />
              </g>

              <!-- 8. Shenzhen (深圳拓荒牛与特区) -->
              <g id="badge-icon-shenzhen">
                <circle cx="0" cy="0" r="16" fill="#1f2738" stroke="#ffd466" stroke-width="1.8" />
                <rect x="-3" y="-12" width="6" height="18" fill="#38bdf8" />
                <rect x="-7" y="-8" width="4" height="14" fill="#0284c7" />
                <rect x="3" y="-5" width="4" height="11" fill="#0284c7" />
              </g>

              <!-- 9. Xibaipo (西柏坡小院) -->
              <g id="badge-icon-xibaipo">
                <circle cx="0" cy="0" r="16" fill="#1f2738" stroke="#ffd466" stroke-width="1.8" />
                <rect x="-8" y="-4" width="16" height="11" fill="#a16207" />
                <polygon points="-10,-4 0,-10 10,-4" fill="#713f12" />
                <circle cx="0" cy="2" r="2.5" fill="#ffd466" />
              </g>
"""

if '<g id="planted-flag-symbol">' in html and 'badge-icon-yanan' not in html:
    html = html.replace('<g id="planted-flag-symbol">', landmark_defs + '\n              <g id="planted-flag-symbol">')
    print("Injected Landmark SVG Icon Defs.")

# 6. Update the node rendering loop in JS to use 3D Landmark Pins
landmark_pin_js = """
        // Map badge icon identifier for each checkpoint
        let iconHref = '#badge-icon-beijing';
        if (cp.id === 'yanan_1937') iconHref = '#badge-icon-yanan';
        else if (cp.id === 'zunyi_1935') iconHref = '#badge-icon-zunyi';
        else if (cp.id === 'beijing_1921') iconHref = '#badge-icon-redboat';
        else if (cp.id === 'wuchang_1911' || cp.id === 'hankou_wenjiashi') iconHref = '#badge-icon-wuchang';
        else if (cp.id === 'jinggangshan') iconHref = '#badge-icon-jinggangshan';
        else if (cp.id === 'humen' || cp.id === 'guangzhou_coop' || cp.id === 'nanjing_early') iconHref = '#badge-icon-humen';
        else if (cp.id === 'xibaipo_1949') iconHref = '#badge-icon-xibaipo';
        else if (cp.id === 'shenzhen_1992') iconHref = '#badge-icon-shenzhen';

        // Render Landmark 3D Badge Pin
        const badgeUse = document.createElementNS('http://www.w3.org/2000/svg', 'use');
        badgeUse.setAttribute('href', iconHref);
        badgeUse.setAttribute('x', '0');
        badgeUse.setAttribute('y', '0');
        g.appendChild(badgeUse);

        // Radar pulsing outer ring for active node
        if (isActive) {
          const ring = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
          ring.setAttribute('r', '22');
          ring.setAttribute('fill', 'none');
          ring.setAttribute('stroke', cp.act === 2 ? 'var(--red-bright)' : 'var(--gold-bright)');
          ring.setAttribute('stroke-width', '2.5');
          ring.style.animation = 'pulseRadar 1.6s infinite cubic-bezier(0.16, 1, 0.3, 1)';
          g.appendChild(ring);
        }

        // Planted Flag for completed checkpoint!
        if (isCompleted) {
          const flagUse = document.createElementNS('http://www.w3.org/2000/svg', 'use');
          flagUse.setAttribute('href', '#planted-flag-symbol');
          flagUse.setAttribute('x', '10');
          flagUse.setAttribute('y', '-10');
          g.appendChild(flagUse);
        }

        // Node Label with Golden Glow Badge
        const txtBg = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
        txtBg.setAttribute('x', '18');
        txtBg.setAttribute('y', '-9');
        txtBg.setAttribute('width', (cp.name.length * 11 + 22).toString());
        txtBg.setAttribute('height', '18');
        txtBg.setAttribute('rx', '3');
        txtBg.setAttribute('fill', isActive ? 'rgba(197, 155, 39, 0.92)' : 'rgba(19, 23, 34, 0.88)');
        txtBg.setAttribute('stroke', isActive ? '#ffd466' : 'var(--border-bronze)');
        txtBg.setAttribute('stroke-width', '1');
        g.appendChild(txtBg);

        const txt = document.createElementNS('http://www.w3.org/2000/svg', 'text');
        txt.setAttribute('x', '22');
        txt.setAttribute('y', '4');
        txt.setAttribute('font-family', 'var(--font-headline)');
        txt.setAttribute('font-size', '10.5px');
        txt.setAttribute('font-weight', '700');
        txt.setAttribute('fill', isActive ? '#120e06' : '#ffd466');
        txt.textContent = `${cp.num} ${cp.name.split('与')[0].slice(0, 6)}`;
        g.appendChild(txt);
"""

# Replace the old circle node rendering inside CHECKPOINTS.forEach
pattern_old_node = r'\/\/\s*Radar pulsing outer ring[\s\S]*?nodesLayer\.appendChild\(g\);'
if re.search(pattern_old_node, html):
    html = re.sub(pattern_old_node, landmark_pin_js + '\n        nodesLayer.appendChild(g);', html, count=1)
    print("Replaced old circle markers with 3D Landmark Pins.")

# 7. Update renderDossierCard & HUD Update
dossier_and_hud_update = """
      // Update Dossier 3D Showcase & Center Map HUD
      const imgSrc = DIORAMA_DATA[cp.id];
      const descText = `${cp.name} · ${cp.city} (${cp.year})`;

      // 1. Center Map HUD
      const centerHud = document.getElementById('map-center-diorama-hud');
      const hudImg = document.getElementById('hud-diorama-img');
      const hudTitle = document.getElementById('hud-checkpoint-title');
      const hudDesc = document.getElementById('hud-landmark-desc');
      if (centerHud) centerHud.style.display = 'flex';
      if (hudImg && imgSrc) hudImg.src = imgSrc;
      if (hudTitle) hudTitle.textContent = `${cp.num}. ${cp.name} (${cp.year})`;
      if (hudDesc) hudDesc.textContent = descText;

      // 2. Right Dossier Showcase
      const dioramaImg = document.getElementById('diorama-preview-img');
      const dioramaBadge = document.getElementById('diorama-badge-title');
      if (dioramaImg && imgSrc) dioramaImg.src = imgSrc;
      if (dioramaBadge) dioramaBadge.textContent = `3D沙盘放大详细图 · ${cp.name.split('与')[0]}`;
"""

if 'const isCompleted = appState.completedList.includes(cp.id);' in html:
    # insert the clean update
    html = html.replace('const isCompleted = appState.completedList.includes(cp.id);',
                        'const isCompleted = appState.completedList.includes(cp.id);\n' + dossier_and_hud_update)
    print("Injected Dossier and Center HUD update logic.")

# 8. Add toggleCenterHud function
toggle_hud_js = """
    function toggleCenterHud(show) {
      const hud = document.getElementById('map-center-diorama-hud');
      if (hud) {
        hud.style.display = (show === undefined ? (hud.style.display === 'none' ? 'flex' : 'none') : (show ? 'flex' : 'none'));
      }
    }
"""

if 'function expandCurrentDioramaModal() {' in html:
    html = html.replace('function expandCurrentDioramaModal() {', toggle_hud_js + '\n    function expandCurrentDioramaModal() {')
    print("Injected toggleCenterHud function.")

with open(html_path, "w", encoding="utf-8") as f:
    f.write(html)

print(f"Update completed! Final HTML file size: {os.path.getsize(html_path):,} bytes")
