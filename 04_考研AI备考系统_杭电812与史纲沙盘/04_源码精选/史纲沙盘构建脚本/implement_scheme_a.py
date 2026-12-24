# coding: utf-8
import os
import re

html_path = '考研史纲全景交互沙盘.html'
with open(html_path, 'r', encoding='utf-8') as f:
    html = f.read()

print("Refactoring HTML to pure Scheme A: Grand Strategy War Theater...")

# 1. Remove the center HUD from HTML markup if present (since Scheme A places the 3D diorama inside the elegant side drawer)
if '<div id="map-center-diorama-hud"' in html:
    # Remove from <div id="map-center-diorama-hud" to </div>
    pattern_hud = r'<!-- Center Map Floating 3D Diorama HUD[\s\S]*?<\/div>\s*<\/div>'
    html = re.sub(pattern_hud, '', html)
    print("Removed center HUD (cleaner map view for Scheme A).")

# 2. Modernize the Top Bar to be ultra-clean & compact (Military Glass Navbar)
top_navbar_css = """
  /* Scheme A: Ultra-clean Fullscreen Theater CSS */
  html, body {
    width: 100vw;
    height: 100vh;
    margin: 0;
    padding: 0;
    overflow: hidden;
    background: #080c14;
    font-family: var(--font-body);
  }

  .app-viewport {
    width: 100vw;
    height: 100vh;
    max-width: 100vw;
    margin: 0;
    padding: 0;
    display: flex;
    flex-direction: column;
    position: relative;
    overflow: hidden;
  }

  /* Minimalist Tactical Header */
  .top-header {
    position: absolute;
    top: 12px;
    left: 14px;
    right: 14px;
    height: 52px;
    background: rgba(14, 18, 26, 0.88);
    backdrop-filter: blur(14px);
    border: 1px solid var(--border-bronze);
    border-radius: var(--radius-sm);
    padding: 6px 16px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    z-index: 30;
    box-shadow: 0 4px 20px rgba(0,0,0,0.6);
  }

  .title-group {
    display: flex;
    align-items: center;
    gap: 12px;
  }

  .main-title {
    font-family: var(--font-headline);
    font-size: 16px;
    font-weight: 700;
    color: var(--gold-bright);
    letter-spacing: 0.05em;
    white-space: nowrap;
  }

  .act-nav-bar {
    display: flex;
    align-items: center;
    gap: 6px;
    background: rgba(8, 12, 20, 0.85);
    padding: 3px 6px;
    border-radius: 3px;
    border: 1px solid var(--border-dark);
  }

  .act-btn {
    background: transparent;
    border: 1px solid transparent;
    padding: 4px 10px;
    border-radius: 2px;
    cursor: pointer;
    display: flex;
    align-items: center;
    gap: 6px;
    color: var(--text-sub);
    font-size: 12px;
    font-weight: 600;
    transition: all 0.15s;
    white-space: nowrap;
  }

  .act-btn:hover {
    color: var(--text-main);
    background: rgba(255, 255, 255, 0.05);
  }

  .act-btn.active {
    background: var(--gold-dim);
    color: #fff;
    border-color: var(--gold-bright);
    box-shadow: 0 0 8px rgba(229, 176, 68, 0.3);
  }

  /* Main Workspace: 100% Fullscreen Map Container */
  .main-workspace {
    position: absolute;
    inset: 0;
    width: 100vw;
    height: 100vh;
    margin: 0;
    padding: 0;
    border: none;
    border-radius: 0;
  }

  .sandtable-box {
    width: 100%;
    height: 100%;
    position: relative;
  }

  .sandtable-toolbar {
    display: none !important; /* Hide old redundant toolbar */
  }

  #map-viewport {
    width: 100vw !important;
    height: 100vh !important;
    position: absolute;
    inset: 0;
    background: #080c14;
  }

  /* Elegant Floating Bottom Time Scrubber */
  .theater-bottom-dock {
    position: absolute;
    bottom: 14px;
    left: 50%;
    transform: translateX(-50%);
    width: min(840px, 92vw);
    background: rgba(14, 18, 26, 0.9);
    backdrop-filter: blur(14px);
    border: 1.5px solid var(--border-bronze);
    border-radius: var(--radius-sm);
    padding: 8px 16px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    z-index: 30;
    box-shadow: 0 8px 25px rgba(0,0,0,0.7);
  }

  .time-scrubber-inner {
    flex: 1;
    display: flex;
    align-items: center;
    gap: 12px;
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
    max-width: 480px;
  }

  /* Right Commander's Drawer (Slide-in) */
  .dossier-card {
    position: absolute;
    top: 0;
    right: 0;
    bottom: 0;
    width: min(500px, 94vw);
    background: rgba(12, 16, 24, 0.96);
    backdrop-filter: blur(16px);
    border-left: 2px solid var(--gold-bright);
    box-shadow: -12px 0 45px rgba(0,0,0,0.85);
    z-index: 60;
    overflow-y: auto;
    padding: 20px;
    display: flex;
    flex-direction: column;
    gap: 14px;
    transform: translateX(105%);
    transition: transform 0.38s cubic-bezier(0.16, 1, 0.3, 1);
  }

  .dossier-card.active {
    transform: translateX(0);
  }

  .drawer-close-pill {
    position: absolute;
    top: 14px;
    right: 14px;
    background: var(--bg-panel-elevated);
    border: 1px solid var(--border-bronze);
    color: var(--gold-bright);
    padding: 4px 10px;
    border-radius: 3px;
    cursor: pointer;
    font-size: 12px;
    font-weight: 700;
    display: flex;
    align-items: center;
    gap: 4px;
    transition: all 0.15s;
    z-index: 10;
  }

  .drawer-close-pill:hover {
    background: var(--gold-bright);
    color: #000;
  }
"""

# Replace stylesheet section
html = re.sub(r'\/\*\s*Scheme A:[\s\S]*?\.drawer-close-pill:hover\s*\{[\s\S]*?\}', '', html)
html = html.replace('/* Map Terrain Palette */', top_navbar_css + '\n  /* Map Terrain Palette */')
print("Injected Scheme A full-screen CSS.")

# 3. Clean up the Header markup to be ultra-clean
clean_header_markup = """
    <!-- Top Minimalist Tactical Navbar -->
    <header class="top-header">
      <div class="title-group">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="var(--gold-bright)" stroke-width="2"><circle cx="12" cy="12" r="10"/><polygon points="16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88 16.24 7.76"/></svg>
        <span class="main-title">中国近现代史纲要 · 3D战略时空沙盘</span>
        <span style="font-family:var(--font-mono); font-size:11px; color:var(--text-muted); border-left:1px solid var(--border-dark); padding-left:10px;">考研政治 45 天提分冲刺</span>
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
        <button class="btn-action btn-gold" onclick="openDrawer('meetings')">
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1-2.5-2.5Z"/><path d="M6 6h10M6 10h10"/></svg>
          <span>专题库</span>
        </button>
      </div>
    </header>
"""

# Replace header in html
pattern_header = r'<header class="top-header">[\s\S]*?<\/header>'
html = re.sub(pattern_header, clean_header_markup, html, count=1)
print("Updated header markup.")

# 4. Insert Theater Bottom Dock (Replacing old ribbon and timeline slider)
bottom_dock_markup = """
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
            <button class="btn-action" style="padding:4px 8px; font-size:11px;" onclick="resetSandtableZoom()" title="复位视角">
              复位
            </button>
          </div>
"""

# Put bottom dock inside #map-viewport
if 'class="theater-bottom-dock"' not in html:
    html = html.replace('<!-- Bottom Checkpoints Ribbon -->', '')
    html = html.replace('<nav id="checkpoint-ribbon-bar" class="checkpoint-ribbon"', '')
    html = html.replace('</section>', bottom_dock_markup + '\n      </section>')
    print("Injected Theater Bottom Dock.")

# 5. Add Drawer close button
drawer_close_markup = '<button class="drawer-close-pill" onclick="closeDossierDrawer()">收起案卷 ✕</button>'
if 'class="dossier-head"' in html:
    html = html.replace('<div class="dossier-head">', drawer_close_markup + '\n        <div class="dossier-head">')

# 6. Click on map canvas closes drawer if active!
map_click_js = """
    // Click on empty map canvas closes drawer
    const mapStageEl = document.getElementById('map-viewport');
    if (mapStageEl) {
      mapStageEl.addEventListener('click', function(e) {
        if (e.target.tagName === 'svg' || e.target.tagName === 'rect' || e.target.tagName === 'image') {
          closeDossierDrawer();
        }
      });
    }
"""

if 'window.addEventListener(\'DOMContentLoaded\'' in html:
    html = html.replace('renderApp();\n\n      if (window.notebookAppApi',
                        'renderApp();\n' + map_click_js + '\n      if (window.notebookAppApi')

with open(html_path, 'w', encoding='utf-8') as f:
    f.write(html)

print("Finished Scheme A implementation!")
