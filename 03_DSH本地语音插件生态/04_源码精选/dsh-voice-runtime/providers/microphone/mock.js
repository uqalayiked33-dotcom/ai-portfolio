/**
 * MockMicrophoneProvider —— 模拟麦克风采集（不接真实硬件）。
 *
 * 用途：
 *   - 验证 Audio Device Layer 流转（mic → AudioInput → ASR）
 *   - 作为未来真实采集（BrowserMicrophoneProvider 等）的可替换占位
 *
 * 模拟行为：
 *   - start() 立即回调一段构造的 AudioInput；
 *   - 若配置 sourceText，写入 metadata.sourceText 供 MockASRProvider 识别。
 */

export class MockMicrophoneProvider {
  constructor(options = {}) {
    this.id = 'mock-mic'
    this.displayName = 'Mock Microphone'
    /** @type {import('./provider.ts').MockMicrophoneOptions} */
    this.options = options
    this.recording = false
  }

  async start(options = {}, onData) {
    this.recording = true
    const {
      mimeType = 'audio/webm;codecs=opus',
      dataSize = 8,
      sourceText = '模拟麦克风捕获',
      chunkDurationMs = 100,
    } = this.options
    if (typeof onData === 'function') {
      onData({
        mimeType,
        data: new ArrayBuffer(dataSize),
        metadata: { source: 'blob', durationMs: chunkDurationMs, sourceText },
      })
    }
  }

  async stop() {
    this.recording = false
  }

  isRecording() {
    return this.recording
  }
}
