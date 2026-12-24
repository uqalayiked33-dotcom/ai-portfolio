/**
 * Speaker（音频播放）Provider 抽象层。
 *
 * Voice Runtime 只依赖本接口，不依赖任何具体实现。
 * 目标：TTS 输出 AudioOutput → 播放接口。
 *
 * 未来实现：
 *   - 浏览器：BrowserSpeakerProvider（Web Audio API decodeAudioData + AudioBufferSourceNode）
 *   - 桌面原生：node-speaker / ffplay 子进程
 *   - Mock：MockSpeakerProvider（Pipeline 验证占位）
 */

import type { AudioOutput } from '../tts/provider.ts'

/** 播放选项 */
export interface SpeakerPlayOptions {
  /** 音量（0..1，默认 1） */
  volume?: number
  /** 是否等待播放完成（默认 true） */
  sync?: boolean
}

/** Speaker Provider 抽象接口：播放 AudioOutput。 */
export interface SpeakerProvider {
  /** provider 唯一标识，如 'browser-speaker'、'mock-speaker' */
  readonly id: string
  /** 显示名（可选） */
  readonly displayName?: string
  /**
   * 播放一段音频。
   * @param output - TTS 合成的音频。
   * @param options - 播放选项。
   * @returns sync=true 时在播放结束后 resolve；否则立即 resolve。
   */
  play(output: AudioOutput, options?: SpeakerPlayOptions): Promise<void>
  /** 停止播放并释放资源 */
  stop(): Promise<void>
  /** 当前是否在播放 */
  isPlaying(): boolean
}
