/**
 * MockASRProvider —— 模拟语音识别（不接入真实模型）。
 *
 * 用途：
 *   - 验证 Voice Pipeline 全链路（audio → text → agent → output → tts）
 *   - 作为未来真实 ASR（faster-whisper / FunASR 等）的可替换占位
 *
 * 模拟行为：
 *   - 若 AudioInput.metadata[sourceTextField]（默认 'sourceText'）存在，直接返回该文本，
 *     模拟「这段音频被识别成了这段文字」；
 *   - 否则依据音频字节生成确定性文本（mock-audio[hex]），保证任何输入都有输出。
 */

export class MockASRProvider {
  constructor(options = {}) {
    this.id = 'mock-asr'
    this.displayName = 'Mock ASR'
    /** @type {import('./provider.ts').MockASROptions} */
    this.options = options
  }

  async transcribe(input, options) {
    const { latencyMs = 0, sourceTextField = 'sourceText', language: defaultLanguage } = this.options
    if (latencyMs > 0) await new Promise((resolve) => setTimeout(resolve, latencyMs))
    const text = input?.metadata?.[sourceTextField] ?? this.fallbackText(input?.data)
    return {
      text,
      confidence: 0.95,
      meta: { provider: 'mock-asr', language: options?.language ?? defaultLanguage },
    }
  }

  fallbackText(data) {
    const bytes = data instanceof ArrayBuffer ? new Uint8Array(data.slice(0, 4)) : new Uint8Array(0)
    const hex = Array.from(bytes).map((byte) => byte.toString(16).padStart(2, '0')).join('')
    return hex ? `mock-audio[${hex}]` : 'mock-audio[empty]'
  }
}
