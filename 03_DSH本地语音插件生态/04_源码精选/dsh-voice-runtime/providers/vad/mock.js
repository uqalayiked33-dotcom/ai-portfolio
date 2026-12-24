// ── Mock VAD Provider ──────────────────────────────────────────────
// 用于测试的 VAD 实现：基于 audio data 大小模拟检测。
// 支持预设 sequence 模式和随机模式。
// ──────────────────────────────────────────────────────────────────

export class MockVADProvider {
  id = 'mock-vad'
  displayName = 'Mock VAD'

  #sequence = []
  #index = 0

  /**
   * @param {object} [options]
   * @param {string} [options.id] - provider ID
   * @param {boolean[]} [options.sequence] - 预设检测结果序列（true=speaking, false=silence）
   */
  constructor(options = {}) {
    if (options.id) this.id = options.id
    this.#sequence = options.sequence ?? []
  }

  /**
   * 单次检测
   * @param {import('./provider.ts').AudioInput} input
   * @param {import('./provider.ts').VADDetectOptions} [options]
   * @returns {import('./provider.ts').VADResult}
   */
  detect(input, options = {}) {
    // 优先使用预设序列
    let isSpeaking
    if (this.#sequence.length > 0) {
      isSpeaking = this.#sequence[this.#index % this.#sequence.length]
      this.#index++
    } else {
      // 基于 data 大小模拟：data.byteLength > 100 视为 speaking
      isSpeaking = input?.data?.byteLength > 100
    }

    return {
      isSpeaking,
      confidence: isSpeaking ? 0.9 : 0.1,
      timestamp: Date.now(),
      meta: {
        provider: this.id,
        dataSize: input?.data?.byteLength ?? 0,
      },
    }
  }
}
