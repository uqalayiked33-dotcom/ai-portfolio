# coding: utf-8
import os
import re
import base64
import json

print("Reading all diorama images into Base64...")

diorama_mapping = {
    "humen": "diorama_humen.jpg",
    "nanjing_early": "diorama_humen.jpg",      # Early resistance & treaties
    "wuchang_1911": "diorama_wuchang.jpg",    # Wuchang Uprising
    "guangzhou_coop": "diorama_humen.jpg",    # Guangzhou / First Cooperation
    "beijing_1921": "diorama_redboat.jpg",    # Red Boat 1921
    "hankou_wenjiashi": "diorama_wuchang.jpg",# Hankou / Autumn Harvest
    "jinggangshan": "diorama_jinggangshan.jpg",# Jinggangshan
    "zunyi_1935": "diorama_zunyi.jpg",        # Zunyi Conference
    "yanan_1937": "diorama_yanan.jpg",        # Yan'an Pagoda
    "xibaipo_1949": "diorama_xibaipo.jpg",    # Xibaipo Headquarters
    "beijing_1949_1956": "diorama_beijing.jpg",# Tiananmen Founding
    "beijing_1978": "diorama_beijing.jpg",     # 1978 Turning Point
    "shenzhen_1992": "diorama_shenzhen.jpg",  # Shenzhen Pioneer Bull
    "beijing_new_era": "diorama_beijing.jpg"   # Modern Era Review
}

diorama_b64 = {}
for cp_id, fname in diorama_mapping.items():
    if os.path.exists(fname):
        with open(fname, "rb") as f:
            diorama_b64[cp_id] = f"data:image/jpeg;base64,{base64.b64encode(f.read()).decode('utf-8')}"
    else:
        print(f"Warning: {fname} not found!")

print(f"Base64 dictionary generated for {len(diorama_b64)} checkpoints.")

html_path = "考研史纲全景交互沙盘.html"
with open(html_path, "r", encoding="utf-8") as f:
    html = f.read()

# 1. Add CSS for Diorama Showcase Window in Dossier Card
diorama_css = """
    /* 3D Diorama Showcase Window in Dossier */
    .diorama-showcase-box {
      position: relative;
      background: #080b10;
      border: 1.5px solid var(--border-bronze);
      border-radius: var(--radius-sm);
      overflow: hidden;
      box-shadow: 0 4px 18px rgba(0,0,0,0.6);
      margin-top: 4px;
      cursor: pointer;
      transition: all 0.25s ease;
    }

    .diorama-showcase-box:hover {
      border-color: var(--gold-bright);
      box-shadow: 0 0 16px rgba(229, 176, 68, 0.35);
    }

    .diorama-img-wrap {
      width: 100%;
      height: 190px;
      position: relative;
      overflow: hidden;
    }

    .diorama-img-display {
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
      transition: transform 0.4s ease;
    }

    .diorama-showcase-box:hover .diorama-img-display {
      transform: scale(1.05);
    }

    .diorama-overlay-badge {
      position: absolute;
      top: 8px;
      left: 10px;
      background: rgba(14, 18, 26, 0.88);
      backdrop-filter: blur(4px);
      border: 1px solid var(--border-bronze-light);
      padding: 3px 8px;
      border-radius: 2px;
      font-size: 11px;
      font-weight: 700;
      color: var(--gold-bright);
      display: flex;
      align-items: center;
      gap: 5px;
      z-index: 5;
    }

    .diorama-expand-hint {
      position: absolute;
      bottom: 8px;
      right: 10px;
      background: rgba(14, 18, 26, 0.85);
      border: 1px solid var(--border-bronze);
      padding: 3px 8px;
      border-radius: 2px;
      font-size: 11px;
      color: var(--text-main);
      display: flex;
      align-items: center;
      gap: 5px;
      z-index: 5;
      transition: all 0.15s;
    }

    .diorama-showcase-box:hover .diorama-expand-hint {
      background: var(--gold-dim);
      border-color: var(--gold-bright);
      color: #fff;
    }
"""

if '/* Right Dossier Card */' in html:
    html = html.replace('/* Right Dossier Card */', diorama_css + '\n    /* Right Dossier Card */')

# 2. Add the Diorama Window HTML markup into .dossier-card right under .dossier-head
diorama_markup = """
        <!-- 3D Sandtable Detail Showcase Window (Click to expand) -->
        <div class="diorama-showcase-box" onclick="expandCurrentDioramaModal()" title="点击展开全屏超清3D沙盘微观战术特写">
          <div class="diorama-overlay-badge">
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="m21.12 6.4-6-3.46a2 2 0 0 0-2 0l-6 3.46a2 2 0 0 0-1 1.73v6.93a2 2 0 0 0 1 1.73l6 3.46a2 2 0 0 0 2 0l6-3.46a2 2 0 0 0 1-1.73V8.13a2 2 0 0 0-1-1.73z"/></svg>
            <span id="diorama-badge-title">3D沙盘放大详细图 · 战役微缩特写</span>
          </div>
          <div class="diorama-img-wrap">
            <img id="diorama-preview-img" src="" alt="3D沙盘详细图" class="diorama-img-display">
          </div>
          <div class="diorama-expand-hint">
            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="15 3 21 3 21 9"/><polyline points="9 21 3 21 3 15"/><line x1="21" y1="3" x2="14" y2="10"/><line x1="3" y1="21" x2="10" y2="14"/></svg>
            <span>展开3D特写</span>
          </div>
        </div>
"""

if '<div class="leader-box">' in html and 'diorama-showcase-box' not in html:
    html = html.replace('<div class="leader-box">', diorama_markup + '\n        <div class="leader-box">')

# 3. Add diorama mapping data in JavaScript
diorama_js_data = f"const DIORAMA_DATA = {json.dumps(diorama_b64, ensure_ascii=False)};"

if 'const CHECKPOINTS =' in html:
    html = html.replace('const CHECKPOINTS =', diorama_js_data + '\n    const CHECKPOINTS =')

# 4. Update renderDossierCard to update diorama image
render_diorama_code = """
      // Update 3D Diorama Showcase
      const dioramaImg = document.getElementById('diorama-preview-img');
      const dioramaBadge = document.getElementById('diorama-badge-title');
      if (dioramaImg && DIORAMA_DATA[cp.id]) {
        dioramaImg.src = DIORAMA_DATA[cp.id];
      }
      if (dioramaBadge) {
        dioramaBadge.textContent = `3D沙盘放大详细图 · ${cp.name.split('与')[0]}`;
      }
"""

if 'const isCompleted = appState.completedList.includes(cp.id);' in html:
    html = html.replace('const isCompleted = appState.completedList.includes(cp.id);',
                        'const isCompleted = appState.completedList.includes(cp.id);\n' + render_diorama_code)

# 5. Add smooth camera pan/zoom into selectNode
camera_pan_code = """
      // Smoothly pan & focus camera on the 3D map to the selected checkpoint
      if (appState.realistic3DEnabled) {
        const g = document.getElementById('sandtable-transform-layer');
        if (g) {
          // Focus zoom factor 1.35 centered around checkpoint
          const targetZoom = 1.32;
          const offsetX = (1376 / 2 - cp.x) * (targetZoom - 1);
          const offsetY = (768 / 2 - cp.y) * (targetZoom - 1);
          g.style.transition = 'transform 0.45s cubic-bezier(0.16, 1, 0.3, 1)';
          g.setAttribute('transform', `scale(${targetZoom}) translate(${offsetX / targetZoom}, ${offsetY / targetZoom})`);
        }
      }
"""

if 'appState.currentId = cpId;\n      appState.currentAct = cp.act;\n      renderApp();' in html:
    html = html.replace('appState.currentId = cpId;\n      appState.currentAct = cp.act;\n      renderApp();',
                        'appState.currentId = cpId;\n      appState.currentAct = cp.act;\n      renderApp();\n' + camera_pan_code)

# 6. Add expandCurrentDioramaModal function
modal_expand_js = """
    function expandCurrentDioramaModal() {
      const cp = CHECKPOINTS.find(c => c.id === appState.currentId) || CHECKPOINTS[0];
      const imgSrc = DIORAMA_DATA[cp.id];
      if (!imgSrc) return;

      const modal = document.getElementById('art-3d-modal');
      const modalImg = modal ? modal.querySelector('img') : null;
      const modalTitle = modal ? modal.querySelector('h3') : null;
      const downloadLink = modal ? modal.querySelector('a') : null;

      if (modalImg) modalImg.src = imgSrc;
      if (modalTitle) modalTitle.textContent = `【3D微缩沙盘放大特写】${cp.name} · ${cp.city} (${cp.year})`;
      if (downloadLink) {
        downloadLink.href = imgSrc;
        downloadLink.download = `${cp.name}_3D沙盘详细图.jpg`;
      }
      if (modal) modal.style.display = 'flex';
    }
"""

if 'function open3DImageModal() {' in html:
    html = html.replace('function open3DImageModal() {', modal_expand_js + '\n    function open3DImageModal() {')

with open(html_path, "w", encoding="utf-8") as f:
    f.write(html)

print(f"Successfully integrated all 3D Diorama showcase features! New HTML file size: {os.path.getsize(html_path):,} bytes")
