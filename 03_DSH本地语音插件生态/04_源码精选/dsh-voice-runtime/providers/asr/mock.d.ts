import type { ASRProvider, ASRResult, ASRTranscribeOptions, AudioInput } from './provider.ts'

export interface MockASROptions {
  /** 从 AudioInput.metadata 读取模拟识别文本的字段名，默认 'sourceText' */
  sourceTextField?: string
  /** 模拟识别延迟（毫秒），默认 0 */
  latencyMs?: number
  /** 模拟识别语言（写进结果 meta），默认不设置 */
  language?: string
}

export declare class MockASRProvider implements ASRProvider {
  readonly id: string
  readonly displayName: string
  constructor(options?: MockASROptions)
  transcribe(input: AudioInput, options?: ASRTranscribeOptions): Promise<ASRResult>
}
