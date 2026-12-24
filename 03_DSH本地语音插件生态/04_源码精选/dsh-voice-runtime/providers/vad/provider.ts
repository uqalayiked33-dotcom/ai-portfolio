/**
 * VAD（Voice Activity Detection）Provider 抽象层。
 *
 * 用于检测音频片段中是否包含人声（speaking）。
 * Voice Runtime 只依赖本接口，不依赖任何具体实现。
 * 未来通过实现本接口即可接入（运行时零修改）：
 *   - Silero VAD（本地 ONNX）
 *   - WebRTC VAD（浏览器/Node）
 *   - 云端 VAD 服务
 *   - 自定义 VAD 算法
 *
 * 当前阶段：只定义接口，不接入真实模型。
 */

import type { AudioInput } from '../asr/provider.ts'

/** VAD 检测结果 */
export interface VADResult {
  /** 是否检测到人声 */
  isSpeaking: boolean
  /** 置信度（0..1） */
  confidence: number
  /** 检测时间戳 */
  timestamp: number
  /** provider 附加信息（能量、概率等，可选） */
  meta?: Record<string, unknown>
}

/** VAD 检测选项 */
export interface VADDetectOptions {
  /** 能量阈值（0..1），低于此值视为 silence */
  energyThreshold?: number
  /** 静音持续时长阈值（毫秒），超过此值视为 silence */
  silenceDurationMs?: number
  /** provider 特定参数透传 */
  [key: string]: unknown
}

/**
 * VAD Provider 抽象接口：audio → isSpeaking。
 *
 * 实现示例（Silero VAD）：
 *   import { VADProvider } from 'dsh-voice-runtime/providers/vad/provider'
 *   export const sileroVADProvider: VADProvider = {
 *     id: 'silero-vad',
 *     detect(input) { /* 本地 Silero 推理 *\/ },
 *   }
 */
export interface VADProvider {
  /** provider 唯一标识，如 'silero-vad'、'webrtc-vad'、'mock-vad' */
  readonly id: string
  /** 显示名（可选） */
  readonly displayName?: string
  /** 单次检测：audio → VADResult */
  detect(input: AudioInput, options?: VADDetectOptions): VADResult
}
