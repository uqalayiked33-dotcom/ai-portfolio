/* ============================================================
 * 2048 — 原版经典 Beige 主题
 * 核心游戏引擎（逻辑与 Gabriele Cirulli 原版一致）
 * ============================================================ */
(function () {
  'use strict';

  var SIZE = 4;                 // 棋盘边长
  var WIN_VALUE = 2048;

  /* ---------- 工具 ---------- */
  function Tile(position, value) {
    this.x = position.x;
    this.y = position.y;
    this.value = value || 2;
    this.previousPosition = null;
    this.mergedFrom = null;
  }

  Tile.prototype.savePosition = function () {
    this.previousPosition = { x: this.x, y: this.y };
  };

  Tile.prototype.updatePosition = function (position) {
    this.x = position.x;
    this.y = position.y;
  };

  /* ---------- 网格 ---------- */
  function Grid(size) {
    this.size = size;
    this.cells = this.empty();
  }

  Grid.prototype.empty = function () {
    var cells = [];
    for (var x = 0; x < this.size; x++) {
      var row = (cells[x] = []);
      for (var y = 0; y < this.size; y++) {
        row.push(null);
      }
    }
    return cells;
  };

  Grid.prototype.randomAvailableCell = function () {
    var cells = this.availableCells();
    if (cells.length) {
      return cells[Math.floor(Math.random() * cells.length)];
    }
    return null;
  };

  Grid.prototype.availableCells = function () {
    var cells = [];
    this.eachCell(function (x, y, tile) {
      if (!tile) cells.push({ x: x, y: y });
    });
    return cells;
  };

  Grid.prototype.eachCell = function (callback) {
    for (var x = 0; x < this.size; x++) {
      for (var y = 0; y < this.size; y++) {
        callback(x, y, this.cells[x][y]);
      }
    }
  };

  Grid.prototype.cellsAvailable = function () {
    return !!this.availableCells().length;
  };

  Grid.prototype.cellContent = function (cell) {
    if (this.withinBounds(cell)) {
      return this.cells[cell.x][cell.y];
    }
    return null;
  };

  Grid.prototype.insertTile = function (tile) {
    this.cells[tile.x][tile.y] = tile;
  };

  Grid.prototype.removeTile = function (tile) {
    this.cells[tile.x][tile.y] = null;
  };

  Grid.prototype.withinBounds = function (position) {
    return position.x >= 0 && position.x < this.size &&
           position.y >= 0 && position.y < this.size;
  };

  /* ---------- 游戏管理 ---------- */
  function Game(size, storage) {
    this.size = size;
    this.storage = storage;
    this.startTiles = 2;
    this.start();
  }

  // 序列化/反序列化（用于断点续玩与撤销）
  Game.prototype.serialize = function () {
    var cells = [];
    for (var x = 0; x < this.size; x++) {
      var row = [];
      for (var y = 0; y < this.size; y++) {
        var t = this.grid.cells[x][y];
        row.push(t ? { x: t.x, y: t.y, value: t.value } : null);
      }
      cells.push(row);
    }
    return {
      grid: { size: this.size, cells: cells },
      score: this.score,
      over: this.over,
      won: this.won,
      keepPlaying: this.keepPlaying
    };
  };

  Game.prototype.restore = function (state) {
    var grid = new Grid(state.grid.size);
    for (var x = 0; x < state.grid.size; x++) {
      for (var y = 0; y < state.grid.size; y++) {
        var c = state.grid.cells[x][y];
        if (c) {
          grid.insertTile(new Tile({ x: c.x, y: c.y }, c.value));
        }
      }
    }
    this.grid = grid;
    this.score = state.score || 0;
    this.over = !!state.over;
    this.won = !!state.won;
    this.keepPlaying = !!state.keepPlaying;

    // 重新判定：恢复的局面若已无可行移动（例如中途退出时正好死局），
    // 必须标记为结束，否则玩家会看到无法操作却无结束提示
    if (!this.over && !this.movesAvailable()) {
      this.over = true;
    }
  };

  Game.prototype.start = function () {
    this.grid = new Grid(this.size);
    this.score = 0;
    this.over = false;
    this.won = false;
    this.keepPlaying = false;
    this.addStartTiles();
  };

  Game.prototype.addStartTiles = function () {
    for (var i = 0; i < this.startTiles; i++) {
      this.addRandomTile();
    }
  };

  Game.prototype.addRandomTile = function () {
    if (this.grid.cellsAvailable()) {
      var value = Math.random() < 0.9 ? 2 : 4;
      var tile = new Tile(this.grid.randomAvailableCell(), value);
      this.grid.insertTile(tile);
    }
  };

  // 保存快照用于撤销
  Game.prototype.snapshot = function () {
    return JSON.stringify(this.serialize());
  };

  Game.prototype.loadSnapshot = function (data) {
    if (!data) return false;
    try {
      this.restore(JSON.parse(data));
      return true;
    } catch (e) {
      return false;
    }
  };

  Game.prototype.prepareTiles = function () {
    this.grid.eachCell(function (x, y, tile) {
      if (tile) {
        tile.mergedFrom = null;
        tile.savePosition();
      }
    });
  };

  Game.prototype.moveTile = function (tile, cell) {
    this.grid.cells[tile.x][tile.y] = null;
    this.grid.cells[cell.x][cell.y] = tile;
    tile.updatePosition(cell);
  };

  Game.prototype.move = function (direction) {
    // 0: up, 1: right, 2: down, 3: left
    if (this.over || (this.won && !this.keepPlaying)) return false;

    var cell;
    var tile;
    var vector = this.getVector(direction);
    var traversals = this.buildTraversals(vector);
    var moved = false;
    var score = 0;
    var merged = [];

    this.saveTilePositions();
    this.prepareTiles();

    traversals.x.forEach(function (x) {
      traversals.y.forEach(function (y) {
        cell = { x: x, y: y };
        tile = this.grid.cellContent(cell);

        if (tile) {
          var positions = this.findFarthestPosition(cell, vector);
          var next = this.grid.cellContent(positions.next);

          if (next && next.value === tile.value && !this.mergesIncluded(merged, next)) {
            var mergedTile = new Tile(positions.next, tile.value * 2);
            mergedTile.mergedFrom = [tile, next];

            this.grid.insertTile(mergedTile);
            this.grid.removeTile(tile);

            tile.updatePosition(positions.next);

            score += mergedTile.value;
            merged.push(mergedTile);

            if (mergedTile.value === WIN_VALUE) this.won = true;
          } else {
            this.moveTile(tile, positions.farthest);
          }

          if (!this.positionsEqual(cell, tile)) {
            moved = true;
          }
        }
      }, this);
    }, this);

    if (moved) {
      this.score += score;
      this.addRandomTile();
      if (!this.movesAvailable()) this.over = true;
    }

    return moved;
  };

  Game.prototype.saveTilePositions = function () {
    this.grid.eachCell(function (x, y, tile) {
      if (tile) tile.savePosition();
    });
  };

  Game.prototype.mergesIncluded = function (merged, tile) {
    for (var i = 0; i < merged.length; i++) {
      if (merged[i].x === tile.x && merged[i].y === tile.y) return true;
    }
    return false;
  };

  Game.prototype.getVector = function (direction) {
    var map = {
      0: { x: 0,  y: -1 }, // up
      1: { x: 1,  y: 0  }, // right
      2: { x: 0,  y: 1  }, // down
      3: { x: -1, y: 0  }  // left
    };
    return map[direction];
  };

  Game.prototype.buildTraversals = function (vector) {
    var traversals = { x: [], y: [] };
    for (var pos = 0; pos < this.size; pos++) {
      traversals.x.push(pos);
      traversals.y.push(pos);
    }
    if (vector.x === 1) traversals.x = traversals.x.reverse();
    if (vector.y === 1) traversals.y = traversals.y.reverse();
    return traversals;
  };

  Game.prototype.findFarthestPosition = function (cell, vector) {
    var previous;
    do {
      previous = cell;
      cell = { x: previous.x + vector.x, y: previous.y + vector.y };
    } while (this.grid.withinBounds(cell) && !this.grid.cellContent(cell));

    return {
      farthest: previous,
      next: cell
    };
  };

  Game.prototype.movesAvailable = function () {
    return this.grid.cellsAvailable() || this.tileMatchesAvailable();
  };

  Game.prototype.tileMatchesAvailable = function () {
    var self = this;
    for (var x = 0; x < this.size; x++) {
      for (var y = 0; y < this.size; y++) {
        var tile = this.grid.cellContent({ x: x, y: y });
        if (tile) {
          for (var direction = 0; direction < 4; direction++) {
            var vector = self.getVector(direction);
            var cell = { x: x + vector.x, y: y + vector.y };
            var other = self.grid.cellContent(cell);
            if (other && other.value === tile.value) return true;
          }
        }
      }
    }
    return false;
  };

  Game.prototype.positionsEqual = function (first, second) {
    return first.x === second.x && first.y === second.y;
  };

  window.Game2048 = {
    Game: Game,
    Tile: Tile,
    Grid: Grid,
    WIN_VALUE: WIN_VALUE
  };
})();
