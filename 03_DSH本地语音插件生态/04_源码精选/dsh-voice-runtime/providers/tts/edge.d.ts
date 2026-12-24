import type { TTSProvider, AudioOutput, TTSSynthesizeOptions } from './provider.ts'

export interface EdgeTTSOptions {
  /** 默认音色，如 'zh-CN-XiaoxiaoNeural' / 'zh-CN-YunxiNeural' */
  voice?: string
  /** 默认语速倍率（1.0 正常） */
  rate?: number
  /** 默认语言（SSML xml:lang），如 'zh-CN' */
  language?: string
  /** 合成超时（毫秒），默认 30000 */
  timeoutMs?: number
}

export declare class EdgeTTSProvider implements TTSProvider {
  readonly id: string
  readonly displayName: string
  constructor(options?: EdgeTTSOptions)
  synthesize(text: string, options?: TTSSynthesizeOptions): Promise<AudioOutput>
}
