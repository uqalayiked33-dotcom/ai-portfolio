/**
 * MockTTSProvider —— 模拟语音合成（不接入真实模型）。
 *
 * 用途：
 *   - 验证 Voice Pipeline 全链路（text → audio）
 *   - 作为未来真实 TTS（Edge TTS / CosyVoice 等）的可替换占位
 *
 * 模拟行为：
 *   - 把文本确定性编码为字节（"MOCK-TTS:<text>"）作为 AudioOutput.data；
 *   - mimeType 声明为 'audio/wav'（消费方无需感知是 mock），
 *     并写入 durationMs / textLength / voice 等元信息。
 */

export class MockTTSProvider {
  constructor(options = {}) {
    this.id = 'mock-tts'
    this.displayName = 'Mock TTS'
    /** @type {import('./provider.ts').MockTTSOptions} */
    this.options = options
  }

  async synthesize(text, options) {
    const payload = `MOCK-TTS:${text ?? ''}`
    const data = new TextEncoder().encode(payload).buffer
    const rate = options?.rate ?? 1
    return {
      mimeType: 'audio/wav',
      data,
      metadata: {
        durationMs: Math.round((payload.length * 60) / Math.max(rate, 0.1)),
        textLength: (text ?? '').length,
        voice: options?.voice,
      },
    }
  }
}
