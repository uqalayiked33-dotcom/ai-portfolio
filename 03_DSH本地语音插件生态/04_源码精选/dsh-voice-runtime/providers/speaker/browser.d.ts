import type { SpeakerProvider, SpeakerPlayOptions } from './provider.ts'
import type { AudioOutput } from '../tts/provider.ts'

export interface BrowserSpeakerOptions {
  /** 注入 AudioContext 构造器（测试 / 非标准环境） */
  AudioContext?: { new (): AudioContext }
}

export declare class BrowserSpeakerProvider implements SpeakerProvider {
  readonly id: string
  readonly displayName: string
  constructor(options?: BrowserSpeakerOptions)
  play(output: AudioOutput, options?: SpeakerPlayOptions): Promise<void>
  stop(): Promise<void>
  isPlaying(): boolean
}
