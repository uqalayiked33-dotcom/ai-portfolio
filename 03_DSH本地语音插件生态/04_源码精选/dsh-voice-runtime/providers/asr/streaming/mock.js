// ── Mock Streaming ASR Provider ────────────────────────────────────
// 用于测试的流式 ASR 实现：模拟分块输出文本。
// 支持预设 sequence 模式、延迟模拟、取消。
// ──────────────────────────────────────────────────────────────────

export class MockStreamingASRProvider {
  id = 'mock-streaming-asr'
  displayName = 'Mock Streaming ASR'

  #sequence = []
  #delayMs = 50
  #index = 0

  /**
   * @param {object} [options]
   * @param {string} [options.id] - provider ID
   * @param {string[]} [options.sequence] - 预设 partial 文本序列
   * @param {number} [options.delayMs] - 每个 partial 之间的延迟（毫秒）
   */
  constructor(options = {}) {
    if (options.id) this.id = options.id
    this.#sequence = options.sequence ?? ['你好', '世界', '！']
    this.#delayMs = options.delayMs ?? 50
  }

  /**
   * 一次性识别（兼容 ASRProvider 接口）
   */
  async transcribe(input, options = {}) {
    const text = this.#sequence.join('')
    return {
      text,
      confidence: 0.9,
      segments: [{ startMs: 0, endMs: 1000, text, confidence: 0.9 }],
      meta: { provider: this.id, streaming: false },
    }
  }

  /**
   * 流式识别：模拟分块输出
   * @param {import('../provider.ts').AudioInput} input
   * @param {import('../provider.ts').ASRStreamCallbacks} callbacks
   * @param {import('../provider.ts').ASRTranscribeOptions} [options]
   * @returns {{ cancel: () => void }} 返回取消控制对象
   */
  transcribeStream(input, callbacks = {}, options = {}) {
    const { onPartial, onFinal, onError } = callbacks
    let cancelled = false
    let timeoutId = null

    const cancel = () => {
      cancelled = true
      if (timeoutId) {
        clearTimeout(timeoutId)
        timeoutId = null
      }
    }

    // 空输入检查
    if (!input?.data || input.data.byteLength === 0) {
      onError?.(new Error('[mock-streaming-asr] empty input'))
      return { cancel }
    }

    // 异步流式输出
    const run = async () => {
      try {
        for (let i = 0; i < this.#sequence.length; i++) {
          if (cancelled) break

          const partialText = this.#sequence.slice(0, i + 1).join('')
          const isFinal = i === this.#sequence.length - 1

          // 延迟模拟
          await new Promise((resolve) => {
            timeoutId = setTimeout(resolve, this.#delayMs)
          })

          if (cancelled) break

          // 输出 partial
          onPartial?.(partialText, false)

          // 最后一个输出 final
          if (isFinal) {
            onFinal?.({
              text: partialText,
              confidence: 0.9,
              segments: [{ startMs: 0, endMs: 1000, text: partialText, confidence: 0.9 }],
              meta: { provider: this.id, streaming: true },
            })
          }
        }
      } catch (err) {
        if (!cancelled) {
          onError?.(err)
        }
      }
    }

    run()

    return { cancel }
  }
}
