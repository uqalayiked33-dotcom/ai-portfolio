// ── Mock Streaming TTS Provider ────────────────────────────────────
// 用于测试的流式 TTS 实现：模拟分块输出音频。
// 支持预设 sequence 模式、延迟模拟、取消。
// ──────────────────────────────────────────────────────────────────

export class MockStreamingTTSProvider {
  id = 'mock-streaming-tts'
  displayName = 'Mock Streaming TTS'

  #chunkCount = 3
  #delayMs = 50
  #chunkSize = 100

  /**
   * @param {object} [options]
   * @param {string} [options.id] - provider ID
   * @param {number} [options.chunkCount] - 分块数量
   * @param {number} [options.delayMs] - 每个 chunk 之间的延迟（毫秒）
   * @param {number} [options.chunkSize] - 每个 chunk 的大小（字节）
   */
  constructor(options = {}) {
    if (options.id) this.id = options.id
    this.#chunkCount = options.chunkCount ?? 3
    this.#delayMs = options.delayMs ?? 50
    this.#chunkSize = options.chunkSize ?? 100
  }

  /**
   * 一次性合成（兼容 TTSProvider 接口）
   */
  async synthesize(text, options = {}) {
    return {
      mimeType: 'audio/mpeg',
      data: new ArrayBuffer(this.#chunkSize * this.#chunkCount),
      metadata: { sampleRate: 24000, channels: 1, durationMs: 1000 },
    }
  }

  /**
   * 流式合成：模拟分块输出
   * @param {string} text
   * @param {import('../provider.ts').TTSSynthesizeOptions} [options]
   * @returns {AsyncIterable<import('../provider.ts').AudioChunk>}
   */
  async *synthesizeStream(text, options = {}) {
    let cancelled = false

    const cancel = () => {
      cancelled = true
    }

    // 存储 cancel 函数供外部调用
    this.#cancelFn = cancel

    try {
      for (let i = 0; i < this.#chunkCount; i++) {
        if (cancelled) return

        // 延迟模拟
        await new Promise((resolve) => setTimeout(resolve, this.#delayMs))

        if (cancelled) return

        const isFinal = i === this.#chunkCount - 1
        const chunkData = new ArrayBuffer(this.#chunkSize)

        yield {
          data: chunkData,
          mimeType: 'audio/mpeg',
          final: isFinal,
        }
      }
    } catch (err) {
      if (!cancelled) {
        throw err
      }
    }
  }

  /**
   * 取消流式合成
   */
  cancel() {
    if (this.#cancelFn) {
      this.#cancelFn()
      this.#cancelFn = null
    }
  }

  #cancelFn = null
}
