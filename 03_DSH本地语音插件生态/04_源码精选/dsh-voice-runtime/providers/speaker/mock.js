/**
 * MockSpeakerProvider —— 模拟音频播放（不接真实扬声器）。
 *
 * 用途：
 *   - 验证 Audio Device Layer 流转（TTS AudioOutput → play）
 *   - 作为未来真实播放（BrowserSpeakerProvider 等）的可替换占位
 *
 * 模拟行为：
 *   - play() 记录最近一次播放的 output 与 options（供断言）；
 *   - 不真正出声。
 */

export class MockSpeakerProvider {
  constructor(options = {}) {
    this.id = 'mock-speaker'
    this.displayName = 'Mock Speaker'
    /** @type {import('./provider.ts').MockSpeakerOptions} */
    this.options = options
    this.playing = false
    this.lastPlayed = null
  }

  async play(output, options = {}) {
    this.lastPlayed = { output, options }
    this.playing = true
    this.playing = false
  }

  async stop() {
    this.playing = false
  }

  isPlaying() {
    return this.playing
  }
}
