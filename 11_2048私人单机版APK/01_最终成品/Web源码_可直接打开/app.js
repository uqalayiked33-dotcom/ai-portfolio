/* ============================================================
 * 2048 — 应用层：渲染 / 输入 / 存储 / 撤销 / 音效
 * ============================================================ */
(function () {
  'use strict';

  var WIN_VALUE = window.Game2048.WIN_VALUE;

  /* ---------- 本地存储 ---------- */
  var store = {
    get: function (key) {
      try { return window.localStorage.getItem(key); }
      catch (e) { return null; }
    },
    set: function (key, val) {
      try { window.localStorage.setItem(key, val); } catch (e) {}
    },
    remove: function (key) {
      try { window.localStorage.removeItem(key); } catch (e) {}
    }
  };

  var KEY_BEST = 'game2048.bestScore';
  var KEY_STATE = 'game2048.gameState';
  var KEY_SNAPSHOT = 'game2048.snapshot';

  /* ---------- 音效（WebAudio 合成，无需音频文件） ---------- */
  var Sound = {
    ctx: null,
    enabled: true,

    ensure: function () {
      if (!this.ctx) {
        var AC = window.AudioContext || window.webkitAudioContext;
        if (AC) this.ctx = new AC();
      }
      if (this.ctx && this.ctx.state === 'suspended') this.ctx.resume();
      return !!this.ctx;
    },

    beep: function (freq, duration, type, gain) {
      if (!this.enabled || !this.ensure()) return;
      var ctx = this.ctx;
      var osc = ctx.createOscillator();
      var g = ctx.createGain();
      osc.type = type || 'sine';
      osc.frequency.value = freq;
      g.gain.setValueAtTime(gain || 0.08, ctx.currentTime);
      g.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + duration);
      osc.connect(g);
      g.connect(ctx.destination);
      osc.start();
      osc.stop(ctx.currentTime + duration);
    },

    move: function () { this.beep(180, 0.06, 'triangle', 0.05); },
    merge: function () { this.beep(420, 0.12, 'sine', 0.09); },
    win: function () {
      var self = this;
      [523, 659, 784, 1047].forEach(function (f, i) {
        setTimeout(function () { self.beep(f, 0.25, 'sine', 0.1); }, i * 130);
      });
    },
    over: function () {
      var self = this;
      [330, 262, 196].forEach(function (f, i) {
        setTimeout(function () { self.beep(f, 0.3, 'sine', 0.09); }, i * 180);
      });
    }
  };

  /* ---------- 尺寸计算 ---------- */
  var elGrid = document.getElementById('grid-container');
  var elTile = document.getElementById('tile-container');
  var elScore = document.getElementById('score');
  var elBest = document.getElementById('best');
  var elMsg = document.getElementById('game-message');
  var elMsgText = document.getElementById('message-text');
  var elUndo = document.getElementById('undo');
  var SIZE = 4;
  var GAP = 12;

  var cellSize = 100;
  var boardPx = 0;

  function computeMetrics() {
    var containerWidth = document.querySelector('.container').clientWidth;
    var inner = containerWidth - 32;          // container padding 16*2
    // 棋盘宽度 = 4*cell + 3*gap，反推 cell
    cellSize = Math.floor((inner - GAP * (SIZE - 1)) / SIZE);
    boardPx = cellSize * SIZE + GAP * (SIZE - 1);

    var root = document.documentElement.style;
    root.setProperty('--cell-size', cellSize + 'px');
    root.setProperty('--gap', GAP + 'px');

    var baseFont = Math.floor(cellSize * 0.42);
    if (baseFont < 26) baseFont = 26;
    root.setProperty('--tile-font', baseFont + 'px');

    elGrid.style.width = boardPx + 'px';
    elGrid.style.height = boardPx + 'px';
    elTile.style.width = boardPx + 'px';
    elTile.style.height = boardPx + 'px';
  }

  function posToPx(x, y) {
    return { left: x * (cellSize + GAP), top: y * (cellSize + GAP) };
  }

  /* ---------- 游戏实例 ---------- */
  var game = new window.Game2048.Game(SIZE, store);
  var bestScore = parseInt(store.get(KEY_BEST) || '0', 10) || 0;
  var lastSnapshot = null;

  /* ---------- 渲染 ---------- */
  function buildGrid() {
    elGrid.innerHTML = '';
    for (var i = 0; i < SIZE * SIZE; i++) {
      var cell = document.createElement('div');
      cell.className = 'grid-cell';
      elGrid.appendChild(cell);
    }
  }

  function clearContainer(node) {
    while (node.firstChild) node.removeChild(node.firstChild);
  }

  function positionClass(pos) {
    return 'tile-position-' + (pos.x + 1) + '-' + (pos.y + 1);
  }

  function addTile(tile) {
    var wrapper = document.createElement('div');
    var inner = document.createElement('div');

    var position = tile.previousPosition || { x: tile.x, y: tile.y };
    var p = posToPx(position.x, position.y);

    wrapper.className = 'tile tile-' + tile.value + ' ' + positionClass(position);
    wrapper.style.transform = 'translate(' + p.left + 'px, ' + p.top + 'px)';

    inner.className = 'tile-inner';
    inner.textContent = tile.value;

    if (tile.previousPosition) {
      // 移动过来的方块：先放在旧位置，下一帧再移到新位置
      window.requestAnimationFrame(function () {
        var np = posToPx(tile.x, tile.y);
        wrapper.style.transform = 'translate(' + np.left + 'px, ' + np.top + 'px)';
        wrapper.className = 'tile tile-' + tile.value + ' ' + positionClass({ x: tile.x, y: tile.y });
      });
    } else if (tile.mergedFrom) {
      wrapper.className += ' tile-merged';
      // 合并产物放在目标位置
      var mp = posToPx(tile.x, tile.y);
      wrapper.style.transform = 'translate(' + mp.left + 'px, ' + mp.top + 'px)';
    } else {
      wrapper.className += ' tile-new';
    }

    wrapper.appendChild(inner);
    elTile.appendChild(wrapper);
  }

  function updateScore(score, gained) {
    // 只更新数字文本，不受飘字节点影响
    elScore.textContent = score;
    if (gained > 0) {
      // 加分飘字：作为 .scores-container 的子节点插入，
      // 按分数框实际水平位置绝对定位锚定在其正上方。
      // 不进入文档流、不写入 elScore，因此既不顶高棋盘（无重排抖动），
      // 也不污染分数文本
      var addition = document.createElement('div');
      addition.className = 'score-addition';
      addition.textContent = '+' + gained;

      // 以 .scores-container 为定位上下文，计算分数框的水平偏移
      var host = elScore.parentNode;
      var hostRect = host.getBoundingClientRect();
      var scoreRect = elScore.getBoundingClientRect();
      var offsetLeft = scoreRect.left - hostRect.left;
      addition.style.left = Math.round(offsetLeft) + 'px';

      host.insertBefore(addition, elScore);
      // 动画结束后移除，避免节点堆积
      setTimeout(function () {
        if (addition.parentNode) addition.parentNode.removeChild(addition);
      }, 720);
    }
  }

  function updateBest() {
    elBest.textContent = bestScore;
  }

  function message(win) {
    if (win) {
      elMsg.className = 'game-message game-won';
      elMsgText.textContent = '你赢了！';
    } else {
      elMsg.className = 'game-message game-over';
      elMsgText.textContent = '游戏结束';
    }
  }

  function clearMessage() {
    elMsg.className = 'game-message';
  }

  function actuate(gained) {
    window.requestAnimationFrame(function () {
      clearContainer(elTile);
      game.grid.eachCell(function (x, y, tile) {
        if (tile) addTile(tile);
      });
      updateScore(game.score, gained);
      if (game.score > bestScore) {
        bestScore = game.score;
        store.set(KEY_BEST, String(bestScore));
      }
      updateBest();
      refreshUndoButton();
      saveState();

      if (game.over) {
        message(false);
        Sound.over();
      } else if (game.won && !game.keepPlaying) {
        message(true);
        Sound.win();
      }
    });
  }

  /* ---------- 持久化 ---------- */
  function saveState() {
    store.set(KEY_STATE, JSON.stringify(game.serialize()));
  }

  function loadState() {
    var raw = store.get(KEY_STATE);
    if (!raw) return false;
    try {
      game.restore(JSON.parse(raw));
      return true;
    } catch (e) {
      return false;
    }
  }

  /* ---------- 撤销 ---------- */
  function refreshUndoButton() {
    if (lastSnapshot) elUndo.classList.remove('disabled');
    else elUndo.classList.add('disabled');
  }

  function takeSnapshot() {
    lastSnapshot = game.snapshot();
    store.set(KEY_SNAPSHOT, lastSnapshot);
    refreshUndoButton();
  }

  function undo() {
    if (!lastSnapshot) return;
    if (game.loadSnapshot(lastSnapshot)) {
      clearMessage();
      lastSnapshot = null;
      store.remove(KEY_SNAPSHOT);
      actuate(0);
    }
  }

  /* ---------- 操作 ---------- */
  function move(direction) {
    if (game.over) return;
    if (game.won && !game.keepPlaying) return;

    var before = game.score;
    var beforeGrid = game.snapshot();

    if (game.move(direction)) {
      var gained = game.score - before;
      // 记录可撤销快照（本回合开始前的状态）
      lastSnapshot = beforeGrid;
      store.set(KEY_SNAPSHOT, beforeGrid);

      if (gained > 0) Sound.merge();
      else Sound.move();

      actuate(gained);
    }
  }

  function restart() {
    lastSnapshot = null;
    store.remove(KEY_SNAPSHOT);
    game.start();
    clearMessage();
    actuate(0);
  }

  /* ---------- 键盘 ---------- */
  var keyMap = {
    38: 0, 39: 1, 40: 2, 37: 3,   // 方向键
    75: 0, 76: 1, 74: 2, 72: 3,   // vim
    87: 0, 68: 1, 83: 2, 65: 3    // wasd
  };

  document.addEventListener('keydown', function (event) {
    var modifiers = event.altKey || event.ctrlKey || event.metaKey || event.shiftKey;
    var mapped = keyMap[event.which];
    if (!modifiers && mapped !== undefined) {
      event.preventDefault();
      move(mapped);
    }
    if (event.which === 82) restart();          // R 重开
    if (event.which === 90) undo();             // Z 撤销
  });

  /* ---------- 触摸 / 滑动 ---------- */
  var touchStartX = 0, touchStartY = 0, touching = false;
  var THRESHOLD = 24;

  var board = document.querySelector('.game-container');

  board.addEventListener('touchstart', function (event) {
    if (event.touches.length > 1) return;
    touching = true;
    touchStartX = event.touches[0].clientX;
    touchStartY = event.touches[0].clientY;
  }, { passive: true });

  board.addEventListener('touchmove', function (event) {
    event.preventDefault();
  }, { passive: false });

  board.addEventListener('touchend', function (event) {
    if (!touching) return;
    touching = false;
    var dx = event.changedTouches[0].clientX - touchStartX;
    var dy = event.changedTouches[0].clientY - touchStartY;
    var absX = Math.abs(dx), absY = Math.abs(dy);
    if (Math.max(absX, absY) < THRESHOLD) return;
    if (absX > absY) move(dx > 0 ? 1 : 3);
    else move(dy > 0 ? 2 : 0);
  });

  // 桌面端鼠标拖拽
  var mouseStart = null;
  board.addEventListener('mousedown', function (event) {
    mouseStart = { x: event.clientX, y: event.clientY };
  });
  document.addEventListener('mouseup', function (event) {
    if (!mouseStart) return;
    var dx = event.clientX - mouseStart.x;
    var dy = event.clientY - mouseStart.y;
    mouseStart = null;
    var absX = Math.abs(dx), absY = Math.abs(dy);
    if (Math.max(absX, absY) < THRESHOLD) return;
    if (absX > absY) move(dx > 0 ? 1 : 3);
    else move(dy > 0 ? 2 : 0);
  });

  /* ---------- 按钮绑定 ---------- */
  document.getElementById('restart').addEventListener('click', function () {
    Sound.ensure();
    restart();
  });

  elUndo.addEventListener('click', function () {
    Sound.ensure();
    undo();
  });

  document.getElementById('retry').addEventListener('click', function () {
    restart();
  });

  document.getElementById('keep-playing').addEventListener('click', function () {
    game.keepPlaying = true;
    clearMessage();
    saveState();
  });

  /* ---------- 窗口尺寸变化 ---------- */
  var resizeTimer = null;
  window.addEventListener('resize', function () {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(function () {
      computeMetrics();
      actuate(0);
    }, 100);
  });

  /* ---------- 启动 ---------- */
  function init() {
    computeMetrics();
    buildGrid();
    lastSnapshot = store.get(KEY_SNAPSHOT);
    if (!loadState()) {
      game.start();
    }
    if (game.over) message(false);
    else if (game.won && !game.keepPlaying) message(true);
    updateBest();
    refreshUndoButton();
    actuate(0);
  }

  init();
})();
