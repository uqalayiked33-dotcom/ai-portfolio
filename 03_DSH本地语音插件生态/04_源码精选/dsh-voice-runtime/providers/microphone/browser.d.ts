import type { MicrophoneProvider, MicStartOptions } from './provider.ts'
import type { AudioInput } from '../asr/provider.ts'

export interface BrowserMicrophoneOptions {
  /** 注入 mediaDevices（测试 / 非标准环境） */
  mediaDevices?: MediaDevices
  /** 注入 MediaRecorder 构造器（测试 / 非标准环境） */
  MediaRecorder?: typeof MediaRecorder
}

export declare class BrowserMicrophoneProvider implements MicrophoneProvider {
  readonly id: string
  readonly displayName: string
  constructor(options?: BrowserMicrophoneOptions)
  start(options?: MicStartOptions, onData?: (input: AudioInput) => void): Promise<void>
  stop(): Promise<void>
  isRecording(): boolean
}
