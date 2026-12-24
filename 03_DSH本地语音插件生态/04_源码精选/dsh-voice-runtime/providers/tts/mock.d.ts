import type { AudioOutput, TTSProvider, TTSSynthesizeOptions } from './provider.ts'

export interface MockTTSOptions {
  /** 模拟音色名（写进结果 metadata.voice 的兜底值），默认不设置 */
  voice?: string
}

export declare class MockTTSProvider implements TTSProvider {
  readonly id: string
  readonly displayName: string
  constructor(options?: MockTTSOptions)
  synthesize(text: string, options?: TTSSynthesizeOptions): Promise<AudioOutput>
}
