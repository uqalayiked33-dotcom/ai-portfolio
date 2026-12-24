/**
 * Microphone（麦克风采集）Provider 抽象层。
 *
 * Voice Runtime 只依赖本接口，不依赖任何具体实现。
 * 目标：麦克风产生 AudioInput → 调用 ASR Provider。
 *
 * 未来实现：
 *   - 浏览器：BrowserMicrophoneProvider（MediaRecorder / getUserMedia）
 *   - 桌面原生：node-record-lpcm16 / AudioWorklet 桥
 *   - Mock：MockMicrophoneProvider（Pipeline 验证占位）
 */

import type { AudioInput } from '../asr/provider.ts'

/** 采集启动选项 */
export interface MicStartOptions {
  /** 每个数据段时长（毫秒）；MediaRecorder timeslice */
  chunkDurationMs?: number
  /** 期望的音频 MIME 类型，如 'audio/webm;codecs=opus' */
  mimeType?: string
  /** 期望采样率（Hz） */
  sampleRate?: number
  /** 声道数 */
  channels?: number
}

/** Microphone Provider 抽象接口：采集音频 → AudioInput。 */
export interface MicrophoneProvider {
  /** provider 唯一标识，如 'browser-mic'、'mock-mic' */
  readonly id: string
  /** 显示名（可选） */
  readonly displayName?: string
  /**
   * 请求权限并开始采集。
   * @param options - 采集参数（采样率/声道/分段时长/MIME）。
   * @param onData - 每个音频段就绪时回调（产出 AudioInput）；持续采集时多次调用。
   */
  start(options?: MicStartOptions, onData?: (input: AudioInput) => void): Promise<void>
  /** 停止采集并释放资源 */
  stop(): Promise<void>
  /** 当前是否在采集 */
  isRecording(): boolean
}
