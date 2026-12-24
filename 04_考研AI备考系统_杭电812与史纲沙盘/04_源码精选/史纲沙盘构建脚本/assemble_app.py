# coding: utf-8
import os
import json
import builder_parts.part1_head_css as p1
import builder_parts.part2_svg_data as p2
import builder_parts.part3_checkpoints as p3
import builder_parts.part4_drawer_data as p4
import builder_parts.part5_js_engine as p5

print("Assembling final HTML file...")

HTML_BODY_LAYOUT = """
  <!-- App Viewport Wrap -->
  <div class="app-viewport">

    <!-- Top Dossier Masthead Header -->
    <header class="top-header">
      <div class="header-row-1">
        <div class="title-group">
          <div class="title-badge-row">
            <span class="badge-stamp">
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
              考研政治 45 天提分冲刺 · 史纲时空全景沙盘
            </span>
            <span style="font-family:var(--font-mono); font-size:11px; color:var(--text-muted);">DOC: KAOYAN-HIST-RED-SANDTABLE</span>
          </div>
          <h1 class="main-title">《中国近现代史纲要》交互式全景时空沙盘与人物闯关记忆系统</h1>
          <p class="main-subtitle">三代领袖时空接力 · 真实老军用浮雕沙盘地理 · 历史决断深层因果推理解密</p>
        </div>

        <div class="header-controls">
          <div class="stat-badge">
            <span class="stat-lbl">革命星火</span>
            <span id="stat-spark" class="stat-val">0 pts</span>
          </div>
          <div class="stat-badge">
            <span class="stat-lbl">据点点亮</span>
            <span id="stat-cleared" class="stat-val">1 / 14</span>
          </div>
          <button class="btn-action" onclick="toggleTheme()" title="切换老军用沙盘与战地羊皮纸风格">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="5"/><path d="M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42"/></svg>
            <span id="lbl-theme-toggle">老军用沙盘</span>
          </button>
          <button class="btn-action" onclick="toggleViewAllMode()" title="全景速览或闯关模式">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M2 12s3-7 10-7 10 7 10 7-3 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/></svg>
            <span id="lbl-view-all">速览全开</span>
          </button>
          <button class="btn-action btn-gold" onclick="openDrawer('meetings')">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1-2.5-2.5Z"/><path d="M6 6h10M6 10h10"/></svg>
            <span>史纲核心专题库</span>
          </button>
        </div>
      </div>

      <!-- 3-Act Perspective Switcher -->
      <nav class="act-nav-bar" aria-label="三代领袖时空接力主线">
        <button id="act-btn-1" class="act-btn active" onclick="switchAct(1)">
          <span class="act-tag">第一幕 · 1840-1925</span>
          <span class="act-name">孙中山篇 · 寻路篇 <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><polygon points="16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88 16.24 7.76"/></svg></span>
          <span class="act-desc">鸦片沉沦、早期改良破产、辛亥推翻帝制与国共携手开天</span>
        </button>

        <button id="act-btn-2" class="act-btn" onclick="switchAct(2)">
          <span class="act-tag">第二幕 · 1919-1956 [主干]</span>
          <span class="act-name">毛泽东篇 · 破局篇 <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M8.5 14.5A2.5 2.5 0 0 0 11 12c0-1.38-.5-2-1-3-1.072-2.143-.224-4.054 2-6 .5 2.5 2 4.9 4 6.5 2 1.6 3 3.5 3 5.5a7 7 0 1 1-14 0c0-1.153.433-2.294 1-3a2.5 2.5 0 0 0 2.5 2.5z"/></svg></span>
          <span class="act-desc">五四觉醒、井冈星火、长征生死转折、延安烽火与建国改制</span>
        </button>

        <button id="act-btn-3" class="act-btn" onclick="switchAct(3)">
          <span class="act-tag">第三幕 · 1978-1992 及新时代</span>
          <span class="act-name">邓小平篇 · 开新篇 <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg></span>
          <span class="act-desc">真理大讨论、十一届三中全会转折、特区试验与南方谈话</span>
        </button>
      </nav>
    </header>

    <!-- Main Workspace Grid: Map on Left, Dossier on Right -->
    <main class="main-workspace">
      
      <!-- Left Column: Antique Sandtable Visual Map -->
      <section class="sandtable-box" aria-label="近代中国战略时空沙盘">
        
        <div class="sandtable-toolbar">
          <div class="sandtable-title-wrap">
            <span class="badge-stamp" style="background:rgba(45, 97, 117, 0.4); color:#75c1de; border-color:var(--blue-bright);">战略要地</span>
            <h2 id="sandtable-current-heading" class="sandtable-heading">第一幕：孙中山寻路篇 · 资产阶级共和国方案之破产</h2>
          </div>

          <div class="timeline-scrubber">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="var(--gold-bright)" stroke-width="2"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
            <span style="font-family:var(--font-mono); font-size:11px; color:var(--text-sub);">年份:</span>
            <span id="year-display" class="year-val-display">1840</span>
            <input id="year-slider" type="range" min="1840" max="2026" value="1840" class="year-range-slider" oninput="onYearSliderInput(this.value)">
          </div>
        </div>

        <!-- SVG Map Container Inserted Here -->
        MAP_STAGE_PLACEHOLDER

        <!-- Bottom Checkpoints Ribbon -->
        <nav id="checkpoint-ribbon-bar" class="checkpoint-ribbon" aria-label="核心战役据点推进条">
          <!-- Injected via JavaScript -->
        </nav>
      </section>

      <!-- Right Column: Tactical Dossier & Exam Crucible Hub -->
      <aside class="dossier-card" aria-label="考研考点深度剖析与破局推演案卷">
        
        <div class="dossier-head">
          <div>
            <span id="dossier-step-tag" class="dossier-tag">据点 01 / 14 · 第一幕</span>
            <h3 id="dossier-checkpoint-title" class="dossier-title">虎门销烟与鸦片沉沦</h3>
          </div>
          <div class="dossier-geo">
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="var(--gold-bright)" stroke-width="2"><path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/></svg>
            <span id="dossier-checkpoint-geo">广东·虎门/广州 (1840)</span>
          </div>
        </div>

        <!-- Leader Voice Monologue Box -->
        <div class="leader-box">
          <div id="leader-stamp-box" class="leader-stamp">孙</div>
          <div class="leader-text-wrap">
            <div id="leader-quote-content" class="leader-quote-text">
              “英夷以鸦片鸩毒华夏，白银漏卮，兵弱国匮！林公虎门一炬，虽壮我民族铁骨，奈何清廷奴颜屈膝、割地求和！吾辈自幼见帝国主义在伶仃洋肆虐，深知若不彻底打碎这具行尸走肉般的封建枷锁，何以拒强权于国门之外？华夏何日方能自立于世界民族之林？！”
            </div>
            <div id="leader-quote-by" class="leader-quote-author">— 孙中山 (近代民主革命先行者 · 历史回眸)</div>
          </div>
        </div>

        <!-- 4-Fold Exam Breakdown Grid -->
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
              <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><path d="m4.93 4.93 4.24 4.24"/><path d="m14.83 9.17 4.24-4.24"/><path d="m14.83 14.83 4.24 4.24"/><path d="m9.17 14.83-4.24 4.24"/></svg>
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

        <!-- Official Golden Sentence Banner -->
        <div class="golden-banner">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="var(--gold-bright)" stroke-width="2" style="flex-shrink:0; margin-top:2px;"><path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/></svg>
          <div>
            <strong style="font-family:var(--font-headline); display:block; margin-bottom:2px; color:var(--gold-bright);">【考研大纲必背官方权威定性金句】</strong>
            <span id="golden-quote-text">“林则徐是近代中国睁眼看世界的第一人；近代中国的两大历史任务是求得民族独立、人民解放与实现国家富强、人民幸福。”</span>
          </div>
        </div>

        <!-- Crucible Quiz Challenge Box -->
        <div class="quiz-crucible">
          <div class="quiz-crucible-head">
            <div class="quiz-title">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="var(--gold-bright)" stroke-width="2"><path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z"/><polyline points="14 2 14 8 20 8"/><path d="m9 15 2 2 4-4"/></svg>
              <span>战役大考：据点推演与真题辨析</span>
            </div>
            <span id="crucible-badge-status" class="badge-stamp">待通关</span>
          </div>

          <p id="quiz-stem-content" class="quiz-stem">
            【考研真题考点】近代中国历次反侵略斗争屡遭失败，其最根本的历史原因是？
          </p>

          <div id="quiz-options-group" class="quiz-opts-group">
            <!-- Dynamically populated options -->
          </div>

          <!-- Answer Feedback Result -->
          <div id="quiz-feedback-box" class="quiz-feedback"></div>

          <div style="display:flex; justify-content:space-between; align-items:center; margin-top:6px;">
            <span style="font-family:var(--font-mono); font-size:11px; color:var(--text-muted);">
              答对即刻占领战区并在沙盘上升起战旗
            </span>
            <button id="btn-advance-node" class="btn-action btn-gold" style="display:none;" onclick="advanceToNextNode()">
              进军下一据点 <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>
            </button>
          </div>
        </div>

      </aside>

    </main>

  </div>

  <!-- Drawer Modal: Detailed Syllabus Compendium & Comparison Tables -->
  <div id="compendium-drawer" class="drawer-backdrop" onclick="closeDrawerOnBackdrop(event)">
    <div class="drawer-panel" onclick="event.stopPropagation()">
      
      <div class="drawer-head">
        <h3 class="drawer-head-title">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1-2.5-2.5Z"/><path d="M6 6h10M6 10h10"/></svg>
          <span>《史纲》核心高频考点大纲速查谱牒</span>
        </h3>
        <button class="btn-action" style="padding:4px 8px;" onclick="closeDrawer()">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>

      <nav class="drawer-nav-tabs">
        <button id="tab-btn-meetings" class="drawer-tab-btn active" onclick="switchDrawerTab('meetings')">历次重要会议脉络表</button>
        <button id="tab-btn-land" class="drawer-tab-btn" onclick="switchDrawerTab('land')">土地政策百年演变对照</button>
        <button id="tab-btn-works" class="drawer-tab-btn" onclick="switchDrawerTab('works')">毛泽东经典著作理论清单</button>
        <button id="tab-btn-answers" class="drawer-tab-btn" onclick="switchDrawerTab('answers')">两个答案与十个坚持</button>
        <button id="tab-btn-template" class="drawer-tab-btn" onclick="switchDrawerTab('template')">36题大题答题万能模板</button>
        <button id="tab-btn-trap_concepts" class="drawer-tab-btn" onclick="switchDrawerTab('trap_concepts')">高频易混概念速辨</button>
      </nav>

      <div id="drawer-tab-body" class="drawer-body-wrap">
        <!-- Content will be rendered dynamically -->
      </div>
    </div>
  </div>

  <!-- Victory Full Clear Celebration Modal -->
  <div id="celebration-modal" style="position:fixed; inset:0; background:rgba(0,0,0,0.85); backdrop-filter:blur(6px); z-index:250; display:none; align-items:center; justify-content:center; padding:16px;">
    <div style="background:var(--bg-panel); border:2px solid var(--gold-bright); border-radius:var(--radius-md); max-width:600px; width:100%; padding:28px; text-align:center; box-shadow:0 0 40px rgba(229,176,68,0.4); display:flex; flex-direction:column; gap:16px;">
      <div style="font-size:3.2rem; line-height:1;">🎖️ 🚩</div>
      <h2 style="font-family:var(--font-headline); font-size:1.85rem; color:var(--gold-bright); font-weight:700;">历史星火·全线贯通！</h2>
      <p style="color:var(--text-main); font-size:13.5px; line-height:1.7;">
        你已亲历三代伟人探索、破局、开新的百廿征程！从虎门销烟的民族沉沦，到井冈山与延安的星火燎原，再到深圳特区的春潮涌动，全部14处核心据点均已升起胜利战旗，史纲核心考点因果链条已完整构筑！
      </p>
      <div style="background:var(--bg-base); padding:12px; border-radius:var(--radius-sm); border:1px solid var(--border-bronze); font-family:var(--font-mono); font-size:14px; color:var(--gold-bright);">
        最终革命星火积分：<strong id="victory-spark-score" style="color:var(--red-bright); font-size:1.35rem;">1400 pts</strong> · 考研史纲全考点大圆满
      </div>
      <div style="display:flex; justify-content:center; gap:12px; margin-top:8px;">
        <button class="btn-action" onclick="closeCelebrationModal()">返回沙盘巩固</button>
        <button class="btn-action btn-gold" onclick="openDrawer('template'); closeCelebrationModal();">查看36题满分模板</button>
      </div>
    </div>
  </div>

  <!-- Toast Element -->
  <div id="app-toast" class="toast-box">
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>
    <span id="toast-msg">战报更新！</span>
  </div>
"""

# Replace placeholders
body_with_map = HTML_BODY_LAYOUT.replace("MAP_STAGE_PLACEHOLDER", p2.SVG_MAP_TEMPLATE)

# Inject JS data
js_code = p5.JS_ENGINE_CODE.replace("CHECKPOINTS_DATA_PLACEHOLDER", json.dumps(p3.CHECKPOINTS_DATA, ensure_ascii=False))
js_code = js_code.replace("DRAWER_DATA_PLACEHOLDER", json.dumps(p4.DRAWER_DATA_DICT, ensure_ascii=False))

FINAL_HTML = p1.HEAD_AND_CSS + body_with_map + js_code

target_path = os.path.abspath("考研史纲全景交互沙盘.html")
with open(target_path, "w", encoding="utf-8") as f:
    f.write(FINAL_HTML)

print(f"Assembly completed successfully! Written to: {target_path}")
print(f"File size: {os.path.getsize(target_path):,} bytes")
