import re
import json

html_path = '考研史纲全景交互沙盘.html'
with open(html_path, 'r', encoding='utf-8') as f:
    html = f.read()

# Locate the <script> tag and extract everything outside
script_start = html.find('<script>')
script_end = html.rfind('</script>')
if script_start == -1 or script_end == -1:
    print("Error: script tags not found")
    exit(1)

html_before = html[:script_start + len('<script>')]
html_after = html[script_end:]

# Clean and robust JavaScript code:
clean_js = """
    /* =========================================================================
       APPLICATION DATA & STATE
       ========================================================================= */
    const CHECKPOINTS = CHECKPOINTS_DATA_PLACEHOLDER;
    const DRAWER_DATA = DRAWER_DATA_PLACEHOLDER;
    const DIORAMA_DATA = DIORAMA_DATA_PLACEHOLDER;

    let appState = {
      unlockedList: ['humen'],
      completedList: [],
      currentId: 'humen',
      currentAct: 1,
      sparkScore: 0,
      fogEnabled: true,
      viewAllMode: false,
      terrainRelief: true,
      mapZoom: 1,
      currentTheme: 'military',
      realistic3DEnabled: true,
      quizAnswers: {}
    };

    /* =========================================================================
       LIFECYCLE
       ========================================================================= */
    window.addEventListener('DOMContentLoaded', async function() {
      // Restore state if notebookAppApi available
      if (window.notebookAppApi && typeof window.notebookAppApi.getAppState === 'function') {
        try {
          const saved = await window.notebookAppApi.getAppState();
          if (saved && typeof saved === 'object' && Array.isArray(saved.unlockedList)) {
            appState.unlockedList = saved.unlockedList;
            appState.completedList = saved.completedList || [];
            appState.currentId = saved.currentId || 'humen';
            appState.currentAct = saved.currentAct || 1;
            appState.sparkScore = typeof saved.sparkScore === 'number' ? saved.sparkScore : 0;
            appState.quizAnswers = saved.quizAnswers || {};
          }
        } catch (err) {
          console.warn('Could not restore state:', err);
        }
      }

      // Render the complete application
      renderApp();

      if (window.notebookAppApi && typeof window.notebookAppApi.notifyAppReady === 'function') {
        window.notebookAppApi.notifyAppReady();
      }
    });

    async function persistState() {
      if (window.notebookAppApi && typeof window.notebookAppApi.setAppState === 'function') {
        try {
          await window.notebookAppApi.setAppState({
            unlockedList: appState.unlockedList,
            completedList: appState.completedList,
            currentId: appState.currentId,
            currentAct: appState.currentAct,
            sparkScore: appState.sparkScore,
            quizAnswers: appState.quizAnswers
          });
        } catch (err) {
          console.warn('Save state error:', err);
        }
      }
    }

    /* =========================================================================
       RENDER ENGINE
       ========================================================================= */
    function renderApp() {
      renderStats();
      renderActTabs();
      renderTimeSpine();
      renderSandtableMap();
      renderNodeRibbon();
      renderDossierCard();
    }

    function renderStats() {
      const sparkEl = document.getElementById('stat-spark');
      const clearedEl = document.getElementById('stat-cleared');
      if (sparkEl) sparkEl.textContent = `${appState.sparkScore} pts`;
      if (clearedEl) clearedEl.textContent = `${appState.completedList.length} / ${CHECKPOINTS.length}`;

      const cp = CHECKPOINTS.find(c => c.id === appState.currentId) || CHECKPOINTS[0];
      const yearDisp = document.getElementById('year-display');
      const yearSlider = document.getElementById('year-slider');
      if (yearDisp) yearDisp.textContent = cp.year;
      if (yearSlider) yearSlider.value = cp.year;

      const actTitleEl = document.getElementById('sandtable-current-heading');
      if (actTitleEl) {
        if (appState.currentAct === 1) actTitleEl.textContent = '第一幕：孙中山寻路篇 · 资产阶级共和国方案之破产';
        else if (appState.currentAct === 2) actTitleEl.textContent = '第二幕：毛泽东破局篇 · 农村包围城市与新民主主义胜利';
        else actTitleEl.textContent = '第三幕：邓小平开新篇 · 改革开放与中国特色社会主义';
      }
    }

    function renderActTabs() {
      for (let i = 1; i <= 3; i++) {
        const btn = document.getElementById(`act-btn-${i}`);
        if (btn) {
          if (appState.currentAct === i) btn.classList.add('active');
          else btn.classList.remove('active');
        }
      }
    }

    function renderTimeSpine() {
      const listEl = document.getElementById('time-spine-list');
      if (!listEl) return;
      listEl.innerHTML = '';

      CHECKPOINTS.forEach(cp => {
        const isActive = cp.id === appState.currentId;
        const isUnlocked = appState.viewAllMode || appState.unlockedList.includes(cp.id);
        const isCompleted = appState.completedList.includes(cp.id);

        const item = document.createElement('div');
        item.className = `time-node-item ${isActive ? 'active' : ''}`;
        item.onclick = () => selectNode(cp.id);

        item.innerHTML = `
          <span class="time-dot" style="${isCompleted ? 'background:var(--red-banner);' : ''}"></span>
          <span style="font-family:var(--font-mono); font-size:11px;">${cp.year}</span>
          <span style="overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">${isUnlocked ? cp.name.slice(0, 4) : '锁定'}</span>
        `;
        listEl.appendChild(item);
      });
    }

    function buildSmoothPath(points) {
      if (!points || points.length < 2) return '';
      let d = `M ${points[0].x},${points[0].y}`;
      for (let i = 0; i < points.length - 1; i++) {
        const p0 = points[i];
        const p1 = points[i + 1];
        const midX = (p0.x + p1.x) / 2 - (p1.y - p0.y) * 0.08;
        const midY = (p0.y + p1.y) / 2 + (p1.x - p0.x) * 0.08;
        d += ` Q ${midX},${midY} ${p1.x},${p1.y}`;
      }
      return d;
    }

    function renderSandtableMap() {
      const nodesLayer = document.getElementById('sandtable-nodes-layer');
      const fogLayer = document.getElementById('sandtable-fog-layer');
      if (!nodesLayer || !fogLayer) return;

      nodesLayer.innerHTML = '';
      fogLayer.innerHTML = '';

      const act1Points = [];
      const act2Points = [];
      const act3Points = [];

      CHECKPOINTS.forEach((cp) => {
        const isUnlocked = appState.viewAllMode || appState.unlockedList.includes(cp.id);
        const isCompleted = appState.completedList.includes(cp.id);
        const isActive = cp.id === appState.currentId;

        // Collect path points
        if (isUnlocked || isCompleted) {
          if (cp.act === 1) act1Points.push({ x: cp.x, y: cp.y });
          if (cp.act === 2) act2Points.push({ x: cp.x, y: cp.y });
          if (cp.act === 3) act3Points.push({ x: cp.x, y: cp.y });
        }

        // Fog mask circle if locked
        if (!isUnlocked && appState.fogEnabled && !appState.viewAllMode) {
          const fogCircle = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
          fogCircle.setAttribute('cx', cp.x.toString());
          fogCircle.setAttribute('cy', cp.y.toString());
          fogCircle.setAttribute('r', '45');
          fogCircle.setAttribute('fill', 'url(#grad-fog)');
          fogLayer.appendChild(fogCircle);
        }

        // SVG Node Group (3D Miniature Landmark Badge Pin)
        const g = document.createElementNS('http://www.w3.org/2000/svg', 'g');
        g.setAttribute('class', `landmark-badge-pin ${isActive ? 'active' : ''}`);
        g.setAttribute('id', `svg-node-${cp.id}`);
        g.setAttribute('transform', `translate(${cp.x}, ${cp.y})`);
        g.onclick = () => selectNode(cp.id);

        // Pick specific 3D Miniature Landmark Icon
        let iconHref = '#badge-icon-beijing';
        if (cp.id === 'yanan_1937') iconHref = '#badge-icon-yanan';
        else if (cp.id === 'zunyi_1935') iconHref = '#badge-icon-zunyi';
        else if (cp.id === 'beijing_1921') iconHref = '#badge-icon-redboat';
        else if (cp.id === 'wuchang_1911' || cp.id === 'hankou_wenjiashi') iconHref = '#badge-icon-wuchang';
        else if (cp.id === 'jinggangshan') iconHref = '#badge-icon-jinggangshan';
        else if (cp.id === 'humen' || cp.id === 'guangzhou_coop' || cp.id === 'nanjing_early') iconHref = '#badge-icon-humen';
        else if (cp.id === 'xibaipo_1949') iconHref = '#badge-icon-xibaipo';
        else if (cp.id === 'shenzhen_1992') iconHref = '#badge-icon-shenzhen';

        // Render 3D Landmark Pin Icon
        const badgeUse = document.createElementNS('http://www.w3.org/2000/svg', 'use');
        badgeUse.setAttribute('href', iconHref);
        badgeUse.setAttribute('x', '0');
        badgeUse.setAttribute('y', '0');
        g.appendChild(badgeUse);

        // Radar pulsing outer ring for active node
        if (isActive) {
          const ring = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
          ring.setAttribute('r', '24');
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
          flagUse.setAttribute('x', '12');
          flagUse.setAttribute('y', '-12');
          g.appendChild(flagUse);
        }

        // Golden Badge Pill for Landmark Name
        const txtBg = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
        const labelWidth = cp.name.length * 11 + 24;
        txtBg.setAttribute('x', '20');
        txtBg.setAttribute('y', '-10');
        txtBg.setAttribute('width', labelWidth.toString());
        txtBg.setAttribute('height', '20');
        txtBg.setAttribute('rx', '3');
        txtBg.setAttribute('fill', isActive ? 'rgba(229, 176, 68, 0.95)' : 'rgba(19, 23, 34, 0.92)');
        txtBg.setAttribute('stroke', isActive ? '#ffffff' : 'var(--border-bronze-light)');
        txtBg.setAttribute('stroke-width', '1.2');
        g.appendChild(txtBg);

        const txt = document.createElementNS('http://www.w3.org/2000/svg', 'text');
        txt.setAttribute('x', '24');
        txt.setAttribute('y', '4');
        txt.setAttribute('font-family', 'var(--font-headline)');
        txt.setAttribute('font-size', '11px');
        txt.setAttribute('font-weight', '700');
        txt.setAttribute('fill', isActive ? '#0e0b04' : '#ffd466');
        txt.textContent = `${cp.num} ${cp.name.split('与')[0].slice(0, 6)}`;
        g.appendChild(txt);

        nodesLayer.appendChild(g);
      });

      // Update march curved lines
      const line1 = document.getElementById('route-line-act1');
      const line2 = document.getElementById('route-line-act2');
      const line3 = document.getElementById('route-line-act3');
      if (line1) line1.setAttribute('d', buildSmoothPath(act1Points));
      if (line2) line2.setAttribute('d', buildSmoothPath(act2Points));
      if (line3) line3.setAttribute('d', buildSmoothPath(act3Points));
    }

    function renderNodeRibbon() {
      const ribbon = document.getElementById('checkpoint-ribbon-bar');
      if (!ribbon) return;
      ribbon.innerHTML = '';

      CHECKPOINTS.forEach((cp) => {
        const isUnlocked = appState.viewAllMode || appState.unlockedList.includes(cp.id);
        const isCompleted = appState.completedList.includes(cp.id);
        const isActive = cp.id === appState.currentId;

        const pill = document.createElement('div');
        pill.className = `ribbon-pill ${isActive ? 'active' : ''} ${isCompleted ? 'completed' : ''} ${!isUnlocked ? 'locked' : ''}`;

        let iconMarkup = isCompleted ? '🚩' : (isActive ? '⚡' : (isUnlocked ? '📍' : '🔒'));

        pill.innerHTML = `
          <span>${iconMarkup}</span>
          <span>${cp.num}. ${isUnlocked ? cp.name.slice(0, 6) : '据点锁定'}</span>
          <span style="font-family:var(--font-mono); font-size:10.5px; opacity:0.8;">(${cp.year})</span>
        `;

        if (isUnlocked) {
          pill.onclick = () => selectNode(cp.id);
        }

        ribbon.appendChild(pill);
      });
    }

    function renderDossierCard() {
      const cp = CHECKPOINTS.find(c => c.id === appState.currentId) || CHECKPOINTS[0];
      const isCompleted = appState.completedList.includes(cp.id);
      const currentIndex = CHECKPOINTS.findIndex(c => c.id === cp.id);
      const imgSrc = DIORAMA_DATA[cp.id];
      const descText = `${cp.name} · ${cp.city} (${cp.year})`;

      // 1. Center Map 3D Diorama HUD Popover (Directly on map!)
      const centerHud = document.getElementById('map-center-diorama-hud');
      const hudImg = document.getElementById('hud-diorama-img');
      const hudTitle = document.getElementById('hud-checkpoint-title');
      const hudDesc = document.getElementById('hud-landmark-desc');
      if (centerHud) centerHud.style.display = 'flex';
      if (hudImg && imgSrc) hudImg.src = imgSrc;
      if (hudTitle) hudTitle.textContent = `${cp.num}. ${cp.name} (${cp.year})`;
      if (hudDesc) hudDesc.textContent = descText;

      // 2. Right Dossier 3D Showcase
      const previewImg = document.getElementById('diorama-preview-img');
      const previewBadge = document.getElementById('diorama-badge-title');
      if (previewImg && imgSrc) previewImg.src = imgSrc;
      if (previewBadge) previewBadge.textContent = `3D沙盘放大详细图 · ${cp.name.split('与')[0]}`;

      // 3. Header fields
      const tagEl = document.getElementById('dossier-step-tag');
      const titleEl = document.getElementById('dossier-checkpoint-title');
      const geoEl = document.getElementById('dossier-checkpoint-geo');
      if (tagEl) tagEl.textContent = `据点 ${cp.num} / ${CHECKPOINTS.length} · 第 ${cp.act} 幕`;
      if (titleEl) titleEl.textContent = cp.name;
      if (geoEl) geoEl.textContent = `${cp.city} (${cp.year})`;

      // 4. Leader monologue
      const stampEl = document.getElementById('leader-stamp-box');
      const quoteEl = document.getElementById('leader-quote-content');
      const authorEl = document.getElementById('leader-quote-by');
      if (stampEl) stampEl.textContent = cp.stamp;
      if (quoteEl) quoteEl.textContent = cp.voice;
      if (authorEl) authorEl.textContent = `— ${cp.leader} (${cp.role})`;

      // 5. Core 4-Fold & Trap Sections
      const crisisEl = document.getElementById('text-crisis-body');
      const choiceEl = document.getElementById('text-choice-body');
      const causeEl = document.getElementById('text-cause-body');
      const trapEl = document.getElementById('text-trap-body');
      const quoteTextEl = document.getElementById('golden-quote-text');
      if (crisisEl) crisisEl.innerHTML = cp.crisis;
      if (choiceEl) choiceEl.innerHTML = cp.choice;
      if (causeEl) causeEl.innerHTML = cp.cause;
      if (trapEl) trapEl.innerHTML = cp.trap;
      if (quoteTextEl) quoteTextEl.textContent = cp.quote;

      // 6. Crucible Quiz Challenge
      const badgeStatus = document.getElementById('crucible-badge-status');
      if (badgeStatus) {
        if (isCompleted) {
          badgeStatus.textContent = '已占领 · 战旗飘扬';
          badgeStatus.style.background = 'rgba(46, 125, 79, 0.25)';
          badgeStatus.style.color = 'var(--green-bright)';
          badgeStatus.style.borderColor = 'var(--green-bright)';
        } else {
          badgeStatus.textContent = '战略大考中';
          badgeStatus.style.background = 'rgba(229, 176, 68, 0.15)';
          badgeStatus.style.color = 'var(--gold-bright)';
          badgeStatus.style.borderColor = 'var(--border-bronze-light)';
        }
      }

      const stemEl = document.getElementById('quiz-stem-content');
      if (stemEl) stemEl.textContent = cp.quiz.stem;

      const optsBox = document.getElementById('quiz-options-group');
      const feedbackBox = document.getElementById('quiz-feedback-box');
      const nextBtn = document.getElementById('btn-advance-node');

      if (feedbackBox) {
        feedbackBox.className = 'quiz-feedback';
        feedbackBox.innerHTML = '';
      }

      if (optsBox) {
        optsBox.innerHTML = '';
        cp.quiz.options.forEach(opt => {
          const btn = document.createElement('button');
          btn.className = 'quiz-opt-btn';
          btn.id = `opt-btn-${cp.id}-${opt.id}`;
          btn.innerHTML = `<strong>${opt.id}.</strong> <span>${opt.text}</span>`;

          if (appState.quizAnswers[cp.id] === opt.id || isCompleted) {
            if (opt.correct) btn.classList.add('correct');
          }

          btn.onclick = () => handleAnswerChoice(cp.id, opt);
          optsBox.appendChild(btn);
        });
      }

      if (nextBtn) {
        if (isCompleted && currentIndex < CHECKPOINTS.length - 1) {
          nextBtn.style.display = 'inline-flex';
        } else {
          nextBtn.style.display = 'none';
        }
      }
    }

    /* =========================================================================
       USER ACTIONS & INTERACTIONS
       ========================================================================= */
    function switchAct(actNum) {
      appState.currentAct = actNum;
      const cpInAct = CHECKPOINTS.find(c => c.act === actNum && (appState.viewAllMode || appState.unlockedList.includes(c.id)));
      if (cpInAct) {
        selectNode(cpInAct.id);
      } else {
        renderApp();
      }
      persistState();
    }

    function selectNode(cpId) {
      const cp = CHECKPOINTS.find(c => c.id === cpId);
      if (!cp) return;
      if (!appState.viewAllMode && !appState.unlockedList.includes(cpId)) {
        showToast('该战区处于历史迷雾封锁中，请先攻克前哨关卡！');
        return;
      }
      appState.currentId = cpId;
      appState.currentAct = cp.act;
      renderApp();

      // Smooth camera pan & focus on 3D map
      if (appState.realistic3DEnabled) {
        const g = document.getElementById('sandtable-transform-layer');
        if (g) {
          const targetZoom = 1.28;
          const offsetX = (1376 / 2 - cp.x) * (targetZoom - 1);
          const offsetY = (768 / 2 - cp.y) * (targetZoom - 1);
          g.style.transition = 'transform 0.45s cubic-bezier(0.16, 1, 0.3, 1)';
          g.setAttribute('transform', `scale(${targetZoom}) translate(${offsetX / targetZoom}, ${offsetY / targetZoom})`);
        }
      }

      persistState();
    }

    function onYearSliderInput(val) {
      const year = parseInt(val, 10);
      const yearDisp = document.getElementById('year-display');
      if (yearDisp) yearDisp.textContent = year;

      let closest = CHECKPOINTS[0];
      let minDiff = 99999;
      CHECKPOINTS.forEach(c => {
        const diff = Math.abs(c.year - year);
        if (diff < minDiff && (appState.viewAllMode || appState.unlockedList.includes(c.id))) {
          minDiff = diff;
          closest = c;
        }
      });

      if (closest && closest.id !== appState.currentId) {
        selectNode(closest.id);
      }
    }

    function handleAnswerChoice(cpId, selectedOpt) {
      const cp = CHECKPOINTS.find(c => c.id === cpId);
      if (!cp) return;

      const feedbackBox = document.getElementById('quiz-feedback-box');
      const nextBtn = document.getElementById('btn-advance-node');
      const optBtn = document.getElementById(`opt-btn-${cpId}-${selectedOpt.id}`);

      if (selectedOpt.correct) {
        if (optBtn) optBtn.classList.add('correct');
        if (feedbackBox) {
          feedbackBox.className = 'quiz-feedback show-correct';
          feedbackBox.innerHTML = `<strong>【正确！获得 +100 星火积分 · 战旗已插上据点】</strong><br>${cp.quiz.analysis}`;
        }

        appState.quizAnswers[cpId] = selectedOpt.id;
        if (!appState.completedList.includes(cpId)) {
          appState.completedList.push(cpId);
          appState.sparkScore += 100;
        }

        const currentIndex = CHECKPOINTS.findIndex(c => c.id === cpId);
        if (currentIndex < CHECKPOINTS.length - 1) {
          const nextCp = CHECKPOINTS[currentIndex + 1];
          if (!appState.unlockedList.includes(nextCp.id)) {
            appState.unlockedList.push(nextCp.id);
            showToast(`战役破局！已点亮新关卡：${nextCp.name}`);
          }
          if (nextBtn) nextBtn.style.display = 'inline-flex';
        } else {
          triggerFullClearCelebration();
        }

        renderStats();
        renderActTabs();
        renderTimeSpine();
        renderSandtableMap();
        renderNodeRibbon();
        persistState();
      } else {
        if (optBtn) optBtn.classList.add('incorrect');
        if (feedbackBox) {
          feedbackBox.className = 'quiz-feedback show-error';
          feedbackBox.innerHTML = `<strong>【错选辨析 · 请仔细对照官方定性金句】</strong><br>${cp.quiz.analysis}`;
        }
      }
    }

    function advanceToNextNode() {
      const currentIndex = CHECKPOINTS.findIndex(c => c.id === appState.currentId);
      if (currentIndex < CHECKPOINTS.length - 1) {
        const nextCp = CHECKPOINTS[currentIndex + 1];
        selectNode(nextCp.id);
      }
    }

    function toggleViewAllMode() {
      appState.viewAllMode = !appState.viewAllMode;
      const lbl = document.getElementById('lbl-view-all');
      if (lbl) lbl.textContent = appState.viewAllMode ? '返回闯关' : '速览全开';
      showToast(appState.viewAllMode ? '已开启上帝视角：全盘路线据点一览无余！' : '已返回历史闯关模式！');
      renderApp();
    }

    function toggleTheme() {
      const body = document.body;
      const lbl = document.getElementById('lbl-theme-toggle');
      if (body.classList.contains('theme-parchment')) {
        body.classList.remove('theme-parchment');
        body.classList.add('theme-military');
        if (lbl) lbl.textContent = '老军用沙盘';
        showToast('已切换为：老军用浮雕战役沙盘');
      } else {
        body.classList.remove('theme-military');
        body.classList.add('theme-parchment');
        if (lbl) lbl.textContent = '战地羊皮纸';
        showToast('已切换为：战地做旧羊皮纸风格');
      }
    }

    function toggle3DRealisticView() {
      appState.realistic3DEnabled = !appState.realistic3DEnabled;
      document.body.classList.toggle('realistic-3d-active', appState.realistic3DEnabled);
      const layer = document.getElementById('layer-3d-realistic');
      const lbl = document.getElementById('lbl-3d-mode');

      if (layer) layer.style.opacity = appState.realistic3DEnabled ? '0.94' : '0';
      if (lbl) lbl.textContent = appState.realistic3DEnabled ? '3D写实沙盘: 开启' : '3D写实沙盘: 关闭';

      showToast(appState.realistic3DEnabled ? '已切换至：3D电影级微缩模型沙盘！' : '已切换至：经典战地矢量沙盘！');
      renderSandtableMap();
    }

    function toggleCenterHud(show) {
      const hud = document.getElementById('map-center-diorama-hud');
      if (hud) {
        hud.style.display = (show === undefined ? (hud.style.display === 'none' ? 'flex' : 'none') : (show ? 'flex' : 'none'));
      }
    }

    function toggleSandtableFog() {
      appState.fogEnabled = !appState.fogEnabled;
      const fogEl = document.getElementById('sandtable-fog-layer');
      if (fogEl) {
        fogEl.style.opacity = appState.fogEnabled ? '1' : '0.1';
      }
      showToast(appState.fogEnabled ? '战争迷雾已启用' : '战争迷雾已消除透视');
    }

    function toggleTerrainRelief() {
      appState.terrainRelief = !appState.terrainRelief;
      const reliefEl = document.getElementById('terrain-relief-group');
      if (reliefEl) {
        reliefEl.style.display = appState.terrainRelief ? 'block' : 'none';
      }
      showToast(appState.terrainRelief ? '已显现山川等高线地貌' : '已简化地形');
    }

    function zoomSandtable(factor) {
      appState.mapZoom = Math.min(2.2, Math.max(0.7, appState.mapZoom * factor));
      const g = document.getElementById('sandtable-transform-layer');
      if (g) {
        g.setAttribute('transform', `scale(${appState.mapZoom}) translate(${(1 - appState.mapZoom) * 480}, ${(1 - appState.mapZoom) * 340})`);
      }
    }

    function resetSandtableZoom() {
      appState.mapZoom = 1;
      const g = document.getElementById('sandtable-transform-layer');
      if (g) g.removeAttribute('transform');
    }

    function highlightRoute(actKey) {
      if (actKey === 'act1') switchAct(1);
      else if (actKey === 'act2') switchAct(2);
      else if (actKey === 'act3') switchAct(3);
    }

    function setMapViewMode(mode) {
      resetSandtableZoom();
      showToast('已切换至总览沙盘模式');
    }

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

    function open3DImageModal() {
      expandCurrentDioramaModal();
    }

    function close3DImageModal() {
      const modal = document.getElementById('art-3d-modal');
      if (modal) modal.style.display = 'none';
    }

    function showToast(msg) {
      const toast = document.getElementById('app-toast');
      const text = document.getElementById('toast-msg');
      if (text) text.textContent = msg;
      if (toast) {
        toast.classList.add('active');
        setTimeout(() => toast.classList.remove('active'), 2600);
      }
    }

    /* =========================================================================
       DRAWER COMPENDIUM & VICTORY CELEBRATION
       ========================================================================= */
    function openDrawer(tabName) {
      const drawer = document.getElementById('compendium-drawer');
      if (drawer) drawer.classList.add('active');
      switchDrawerTab(tabName || 'meetings');
    }

    function closeDrawer() {
      const drawer = document.getElementById('compendium-drawer');
      if (drawer) drawer.classList.remove('active');
    }

    function closeDrawerOnBackdrop(e) {
      if (e.target.id === 'compendium-drawer') {
        closeDrawer();
      }
    }

    function switchDrawerTab(tabKey) {
      const bodyEl = document.getElementById('drawer-tab-body');
      if (bodyEl && DRAWER_DATA[tabKey]) {
        bodyEl.innerHTML = DRAWER_DATA[tabKey];
      }

      const tabs = ['meetings', 'land', 'works', 'answers', 'template', 'trap_concepts'];
      tabs.forEach(t => {
        const btn = document.getElementById(`tab-btn-${t}`);
        if (btn) {
          if (t === tabKey) btn.classList.add('active');
          else btn.classList.remove('active');
        }
      });
    }

    function triggerFullClearCelebration() {
      const modal = document.getElementById('celebration-modal');
      const score = document.getElementById('victory-spark-score');
      if (score) score.textContent = `${appState.sparkScore} pts`;
      if (modal) modal.style.display = 'flex';
    }

    function closeCelebrationModal() {
      const modal = document.getElementById('celebration-modal');
      if (modal) modal.style.display = 'none';
    }
"""

# Import data parts to inject
import builder_parts.part3_checkpoints as p3
import builder_parts.part4_drawer_data as p4
import update_diorama_feature as p_diorama

clean_js = clean_js.replace("CHECKPOINTS_DATA_PLACEHOLDER", json.dumps(p3.CHECKPOINTS_DATA, ensure_ascii=False))
clean_js = clean_js.replace("DRAWER_DATA_PLACEHOLDER", json.dumps(p4.DRAWER_DATA_DICT, ensure_ascii=False))

# Use all 9 loaded dioramas
clean_js = clean_js.replace("DIORAMA_DATA_PLACEHOLDER", json.dumps(p_diorama.diorama_b64_map, ensure_ascii=False))

final_html = html_before + "\n" + clean_js + "\n" + html_after

with open(html_path, 'w', encoding='utf-8') as f:
    f.write(final_html)

print("Full clean JS written to HTML successfully.")
