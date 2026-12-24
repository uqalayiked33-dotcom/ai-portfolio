import type { SpeakerProvider, SpeakerPlayOptions } from './provider.ts'
import type { AudioOutput } from '../tts/provider.ts'

export interface MockSpeakerOptions {
  /** 预留：模拟音色 / 设备名 */
  deviceName?: string
}

export declare class MockSpeakerProvider implements SpeakerProvider {
  readonly id: string
  readonly displayName: string
  readonly lastPlayed: { output: AudioOutput; options?: SpeakerPlayOptions } | null
  constructor(options?: MockSpeakerOptions)
  play(output: AudioOutput, options?: SpeakerPlayOptions): Promise<void>
  stop(): Promise<void>
  isPlaying(): boolean
}
