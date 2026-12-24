/**
 * BrowserSpeakerProvider —— 浏览器音频播放（Web Audio API）。
 *
 * 注意：须在浏览器上下文运行（存在 AudioContext / webkitAudioContext），
 * 不能在 Node.js 环境执行。此模块不被 voice.ts（Host 端）加载，
 * 由浏览器端（DSH Client / Web 前端）按需 import 并 register。
 *
 * 流程：decodeAudioData 解码 AudioOutput → AudioBufferSourceNode 播放。
 */

export class BrowserSpeakerProvider {
  constructor(options = {}) {
    this.id = 'browser-speaker'
    this.displayName = 'Browser Speaker (Web Audio)'
    /** @type {import('./provider.ts').BrowserSpeakerOptions} */
    this.options = options
    this.playing = false
    this.audioCtx = null
    this.activeSource = null
  }

  async play(output, options = {}) {
    const AudioContextCtor =
      this.options.AudioContext ??
      globalThis.AudioContext ??
      globalThis.webkitAudioContext
    if (!AudioContextCtor) {
      throw new Error('browser-speaker: AudioContext unavailable (browser context required)')
    }
    if (!output?.data) throw new Error('browser-speaker: play() requires an AudioOutput')

    this.audioCtx ??= new AudioContextCtor()
    // decodeAudioData 会转移 ArrayBuffer，先复制一份
    const buffer = await this.audioCtx.decodeAudioData(output.data.slice(0))

    const source = this.audioCtx.createBufferSource()
    source.buffer = buffer
    const gain = this.audioCtx.createGain()
    gain.gain.value = options.volume ?? 1
    source.connect(gain)
    gain.connect(this.audioCtx.destination)

    this.activeSource = source
    this.playing = true

    const sync = options.sync ?? true
    if (!sync) {
      source.start()
      return
    }
    return new Promise((resolve) => {
      source.onended = () => {
        this.playing = false
        this.activeSource = null
        resolve()
      }
      source.start()
    })
  }

  async stop() {
    try {
      this.activeSource?.stop()
    } catch {
      // 已结束的节点 stop() 会抛错，忽略
    }
    this.playing = false
    this.activeSource = null
  }

  isPlaying() {
    return this.playing
  }
}
