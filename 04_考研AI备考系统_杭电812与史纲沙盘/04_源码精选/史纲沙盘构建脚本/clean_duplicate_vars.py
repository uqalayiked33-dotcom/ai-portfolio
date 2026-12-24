with open('考研史纲全景交互沙盘.html', 'r', encoding='utf-8') as f:
    text = f.read()

# Let's inspect renderDossierCard
idx = text.find('function renderDossierCard() {')
end_idx = text.find('function switchAct(', idx)
print("renderDossierCard block length:", end_idx - idx)

# Clean renderDossierCard block:
clean_render_dossier = """function renderDossierCard() {
      const cp = CHECKPOINTS.find(c => c.id === appState.currentId) || CHECKPOINTS[0];
      const isCompleted = appState.completedList.includes(cp.id);
      const currentIndex = CHECKPOINTS.findIndex(c => c.id === cp.id);
      const imgSrc = DIORAMA_DATA[cp.id];
      const descText = `${cp.name} · ${cp.city} (${cp.year})`;

      // 1. Center Map 3D Diorama HUD Popover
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
"""

text = text[:idx] + clean_render_dossier + text[end_idx:]

with open('考研史纲全景交互沙盘.html', 'w', encoding='utf-8') as f:
    f.write(text)

print("Cleaned renderDossierCard successfully.")
