import type { MicrophoneProvider, MicStartOptions } from './provider.ts'
import type { AudioInput } from '../asr/provider.ts'

export interface MockMicrophoneOptions {
  /** 产出 AudioInput 的 MIME，默认 'audio/webm;codecs=opus' */
  mimeType?: string
  /** 模拟音频字节大小，默认 8 */
  dataSize?: number
  /** 写入 metadata.sourceText（MockASRProvider 会"识别"出这段文本），默认 '模拟麦克风捕获' */
  sourceText?: string
  /** 模拟分段时长（毫秒），默认 100 */
  chunkDurationMs?: number
}

export declare class MockMicrophoneProvider implements MicrophoneProvider {
  readonly id: string
  readonly displayName: string
  constructor(options?: MockMicrophoneOptions)
  start(options?: MicStartOptions, onData?: (input: AudioInput) => void): Promise<void>
  stop(): Promise<void>
  isRecording(): boolean
}
