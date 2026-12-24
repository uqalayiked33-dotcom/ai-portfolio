// src/rhythm/metronome.js
// 乐训 rhythm-training 节拍器（ES module，浏览器端）
// 基于 Web Audio API 的「前瞻调度」（lookahead scheduler）以保证音频/视觉同步误差 <50ms。
// 不使用 setInterval 直接触发声音（抖动大），而是用 AudioContext.currentTime 精确排程。

import { parseTimeSignature } from "../theory/theory.js";

// 调度参数：每 25ms 唤醒一次，向前看 100ms 内的节拍并排程。
const LOOKAHEAD_MS = 25;
const SCHEDULE_AHEAD_SEC = 0.1;

// 音色：强拍（小节首）频率高、弱拍频率低。
const ACCENT_FREQ = 1500;
const WEAK_FREQ = 800;
const CLICK_DUR = 0.03;

export class Metronome {
  /**
   * @param {object} opts
   * @param {AudioContext} [opts.audioContext] 复用外部 AudioContext（可选）
   * @param {(info:{beat:number, beatsPerBar:number, time:number, accent:boolean})=>void} [opts.onTick] 视觉/回调
   */
  constructor(opts = {}) {
    this.bpm = opts.bpm ?? 80;
    this.timeSignature = opts.timeSignature ?? "4/4";
    this.onTick = opts.onTick ?? null;
    this._ctx = opts.audioContext ?? null;
    this._master = null;
    this._timer = null;
    this._nextNoteTime = 0;
    this._beatInBar = 0;
    this._beatsPerBar = parseTimeSignature(this.timeSignature).beatsPerBar;
    this._running = false;
  }

  _ensureContext() {
    if (!this._ctx) {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) throw new Error("当前环境不支持 Web Audio API");
      this._ctx = new AC();
    }
    if (!this._master) {
      this._master = this._ctx.createGain();
      this._master.gain.value = 0.6;
      this._master.connect(this._ctx.destination);
    }
    return this._ctx;
  }

  setBpm(bpm) {
    this.bpm = Math.max(20, Math.min(300, bpm));
  }

  setTimeSignature(sig) {
    this.timeSignature = sig;
    this._beatsPerBar = parseTimeSignature(sig).beatsPerBar;
  }

  get isRunning() {
    return this._running;
  }

  // 生成一次点击：用极短 oscillator + 增益包络，避免爆音。
  _scheduleClick(time, accent) {
    const ctx = this._ctx;
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.frequency.value = accent ? ACCENT_FREQ : WEAK_FREQ;
    osc.type = "square";
    gain.gain.setValueAtTime(0.0001, time);
    gain.gain.exponentialRampToValueAtTime(1.0, time + 0.001);
    gain.gain.exponentialRampToValueAtTime(0.0001, time + CLICK_DUR);
    osc.connect(gain);
    gain.connect(this._master);
    osc.start(time);
    osc.stop(time + CLICK_DUR + 0.01);
  }

  _scheduleBeat(beatTime, beatInBar) {
    const accent = beatInBar % this._beatsPerBar === 0;
    this._scheduleClick(beatTime, accent);
    if (this.onTick) {
      // 视觉回调必须在精确时间触发：用 setTimeout 对齐到 ctx.currentTime。
      const delayMs = Math.max(0, (beatTime - this._ctx.currentTime) * 1000);
      setTimeout(() => {
        if (!this._running) return;
        this.onTick({
          beat: beatInBar,
          beatsPerBar: this._beatsPerBar,
          time: beatTime,
          accent,
        });
      }, delayMs);
    }
  }

  _scheduler() {
    const secPerBeat = 60.0 / this.bpm;
    while (this._nextNoteTime < this._ctx.currentTime + SCHEDULE_AHEAD_SEC) {
      this._scheduleBeat(this._nextNoteTime, this._beatInBar);
      this._nextNoteTime += secPerBeat;
      this._beatInBar = (this._beatInBar + 1) % this._beatsPerBar;
    }
  }

  async start() {
    if (this._running) return;
    this._ensureContext();
    if (this._ctx.state === "suspended") await this._ctx.resume();
    this._running = true;
    this._beatInBar = 0;
    this._nextNoteTime = this._ctx.currentTime + 0.05;
    this._scheduler();
    this._timer = setInterval(() => this._scheduler(), LOOKAHEAD_MS);
  }

  stop() {
    this._running = false;
    if (this._timer) {
      clearInterval(this._timer);
      this._timer = null;
    }
    if (this._master && this._ctx) {
      // 保留 AudioContext 以便复用，仅静音主增益。
      this._master.gain.value = 0.6;
    }
  }
}

// 便捷工厂：直接创建并可配置回调。
export function createMetronome(opts = {}) {
  return new Metronome(opts);
}
