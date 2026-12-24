# coding: utf-8
import os
import base64
import json

print("Reading generated 3D image...")
with open("modern_chinese_history_3d_sandtable.jpg", "rb") as f:
    img_b64 = base64.b64encode(f.read()).decode("utf-8")
img_uri = f"data:image/jpeg;base64,{img_b64}"

html_path = "考研史纲全景交互沙盘.html"
with open(html_path, "r", encoding="utf-8") as f:
    html = f.read()

# 1. Add 3D backdrop into SVG inside #sandtable-transform-layer
backdrop_svg = f"""
              <!-- 3D Realistic Photorealistic Sandtable Base (AI 3D Rendered) -->
              <g id="layer-3d-realistic" style="transition: opacity 0.35s ease;">
                <image href="{img_uri}" x="0" y="0" width="1020" height="720" preserveAspectRatio="xMidYMid slice" opacity="0.94" />
                <!-- Dark vignette overlay for tactical contrast -->
                <rect x="0" y="0" width="1020" height="720" fill="none" stroke="rgba(197, 155, 39, 0.4)" stroke-width="3" />
              </g>
"""

# Insert backdrop before #landmass-base
if 'id="landmass-base"' in html:
    html = html.replace('<path id="landmass-base"', backdrop_svg + '\n              <path id="landmass-base"')
    print("Injected 3D backdrop layer into SVG.")

# 2. Add 3D toggle button in header controls
header_btn_markup = """
          <button class="btn-action btn-gold" id="btn-toggle-3d" onclick="toggle3DRealisticView()" title="切换3D写实微缩沙盘与矢量地形">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="m21.12 6.4-6-3.46a2 2 0 0 0-2 0l-6 3.46a2 2 0 0 0-1 1.73v6.93a2 2 0 0 0 1 1.73l6 3.46a2 2 0 0 0 2 0l6-3.46a2 2 0 0 0 1-1.73V8.13a2 2 0 0 0-1-1.73z"/><polyline points="3.29 7 12 12 20.71 7"/><line x1="12" y1="22" x2="12" y2="12"/></svg>
            <span id="lbl-3d-mode">3D写实沙盘: 开启</span>
          </button>
          <button class="btn-action" onclick="open3DImageModal()" title="查看3D电影级原图大屏展厅">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="2" ry="2"/><circle cx="9" cy="9" r="2"/><path d="m21 15-3.086-3.086a2 2 0 0 0-2.828 0L6 21"/></svg>
            <span>3D原图鉴赏</span>
          </button>
"""

if '<button class="btn-action btn-gold" onclick="openDrawer(\'meetings\')">' in html:
    html = html.replace('<button class="btn-action btn-gold" onclick="openDrawer(\'meetings\')">', header_btn_markup + '\n          <button class="btn-action btn-gold" onclick="openDrawer(\'meetings\')">')
    print("Injected 3D toggle and preview buttons.")

# 3. Add 3D Modal at end of body
modal_3d_markup = f"""
  <!-- Fullscreen 3D Art Gallery Modal -->
  <div id="art-3d-modal" style="position:fixed; inset:0; background:rgba(0,0,0,0.92); backdrop-filter:blur(8px); z-index:300; display:none; align-items:center; justify-content:center; padding:20px;" onclick="close3DImageModal()">
    <div style="background:var(--bg-panel); border:2px solid var(--gold-bright); border-radius:var(--radius-md); max-width:1100px; width:100%; max-height:92vh; display:flex; flex-direction:column; overflow:hidden; box-shadow:0 0 50px rgba(229,176,68,0.5);" onclick="event.stopPropagation()">
      <div style="padding:12px 18px; background:var(--bg-panel-elevated); border-bottom:1px solid var(--border-bronze); display:flex; justify-content:space-between; align-items:center;">
        <div style="display:flex; align-items:center; gap:8px;">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="var(--gold-bright)" stroke-width="2"><path d="m21.12 6.4-6-3.46a2 2 0 0 0-2 0l-6 3.46a2 2 0 0 0-1 1.73v6.93a2 2 0 0 0 1 1.73l6 3.46a2 2 0 0 0 2 0l6-3.46a2 2 0 0 0 1-1.73V8.13a2 2 0 0 0-1-1.73z"/></svg>
          <h3 style="font-family:var(--font-headline); font-size:16px; color:var(--gold-bright); font-weight:700;">中国近现代史纲要 · 3D电影级微缩战略立体沙盘原图</h3>
        </div>
        <div style="display:flex; gap:10px;">
          <a href="{img_uri}" download="近代史纲要3D全景战略沙盘.jpg" class="btn-action btn-gold" style="padding:4px 10px; font-size:12px; text-decoration:none;">下载高清原图</a>
          <button class="btn-action" style="padding:4px 8px;" onclick="close3DImageModal()">✕</button>
        </div>
      </div>
      <div style="flex:1; overflow:auto; padding:12px; display:flex; justify-content:center; align-items:center; background:#080b10;">
        <img src="{img_uri}" alt="3D战略沙盘原图" style="max-width:100%; max-height:76vh; object-fit:contain; border-radius:4px; box-shadow:0 8px 30px rgba(0,0,0,0.8); border:1px solid var(--border-bronze);">
      </div>
      <div style="padding:10px 18px; background:var(--bg-panel-elevated); border-top:1px solid var(--border-dark); font-size:12px; color:var(--text-sub); display:flex; justify-content:space-between; align-items:center;">
        <span>视角：45°倾斜俯瞰微缩沙盘摄影 · 三级阶梯立体地貌 · 核心据点3D微缩雕塑模型（天安门/宝塔山/遵义会议楼/虎门炮台）</span>
        <span style="font-family:var(--font-mono); color:var(--gold-bright);">分辨率: 1376 × 768 HD 3D RENDER</span>
      </div>
    </div>
  </div>
"""

if '<!-- Toast Element -->' in html:
    html = html.replace('<!-- Toast Element -->', modal_3d_markup + '\n  <!-- Toast Element -->')
    print("Injected 3D Art Gallery Modal.")

# 4. Add JS functions for 3D toggling
js_functions = """
    /* 3D Realistic View Controls */
    appState.realistic3DEnabled = true;

    function toggle3DRealisticView() {
      appState.realistic3DEnabled = !appState.realistic3DEnabled;
      const layer = document.getElementById('layer-3d-realistic');
      const landmass = document.getElementById('landmass-base');
      const relief = document.getElementById('terrain-relief-group');
      const lbl = document.getElementById('lbl-3d-mode');

      if (layer) layer.style.opacity = appState.realistic3DEnabled ? '0.94' : '0';
      if (landmass) landmass.style.opacity = appState.realistic3DEnabled ? '0.15' : '1';
      if (relief) relief.style.opacity = appState.realistic3DEnabled ? '0.2' : '0.85';
      if (lbl) lbl.textContent = appState.realistic3DEnabled ? '3D写实沙盘: 开启' : '3D写实沙盘: 关闭';
      
      showToast(appState.realistic3DEnabled ? '已切换至：3D电影级微缩模型沙盘！' : '已切换至：经典战地矢量沙盘！');
    }

    function open3DImageModal() {
      const modal = document.getElementById('art-3d-modal');
      if (modal) modal.style.display = 'flex';
    }

    function close3DImageModal() {
      const modal = document.getElementById('art-3d-modal');
      if (modal) modal.style.display = 'none';
    }
"""

if '/* =========================================================================\n       DRAWER COMPENDIUM & VICTORY CELEBRATION' in html:
    html = html.replace('/* =========================================================================\n       DRAWER COMPENDIUM & VICTORY CELEBRATION', js_functions + '\n    /* =========================================================================\n       DRAWER COMPENDIUM & VICTORY CELEBRATION')
    print("Injected JS functions for 3D mode.")

# Write updated HTML
with open(html_path, "w", encoding="utf-8") as f:
    f.write(html)

print(f"Updated HTML file successfully! New size: {os.path.getsize(html_path):,} bytes")
