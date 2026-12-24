import type { Context } from '@deepseek-ai/cordis'

export interface VoiceOrchestrator {
  /** 启动一轮语音交互（IDLE/INTERRUPTED → LISTENING） */
  start(): void

  /** 结束当前录音（LISTENING → PROCESSING） */
  stop(): void

  /** 打断（任意状态 → INTERRUPTED） */
  interrupt(reason?: string): void

  /** 当前状态 */
  readonly status: 'idle' | 'listening' | 'processing' | 'speaking' | 'interrupted'

  /** 播放完成通知接口：SPEAKING → IDLE */
  onPlaybackFinished(): void

  /** 获取缓存的音频数据 */
  getAudioChunks(): AudioInput[]

  /** 获取最新一个 AudioInput */
  getLastAudioInput(): AudioInput | undefined

  // ── Streaming API（v0.10） ────────────────────────────────────

  /** 启用/禁用 streaming 模式 */
  setStreamingMode(enabled: boolean): void

  /** 获取 streaming 模式状态 */
  readonly streamingMode: boolean

  /** 获取缓存的 partial 文本 */
  getCachedPartials(): Array<{ text: string; isFinal: boolean; timestamp: number }>

  /** 获取最新的 partial 文本 */
  getLastPartialText(): string

  /** 手动取消 streaming */
  cancelStream(): void

  // ── Barge-in API（v0.11） ────────────────────────────────────

  /** 获取中断次数 */
  readonly interruptCount: number

  /** 重置中断计数 */
  resetInterruptCount(): void

  /** 销毁：移除所有事件监听 */
  destroy(): void
}

export declare function createOrchestrator(ctx: Context): VoiceOrchestrator
