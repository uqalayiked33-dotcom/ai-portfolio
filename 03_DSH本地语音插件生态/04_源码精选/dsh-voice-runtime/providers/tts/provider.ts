/**
 * TTS（语音合成）Provider 抽象层。
 *
 * Voice Runtime 只依赖本接口，不依赖任何具体实现。
 * 未来通过实现本接口即可接入（运行时零修改）：
 *   - Edge TTS（微软在线）
 *   - CosyVoice（阿里，本地 / 服务端）
 *   - OpenAI TTS / 云端 TTS
 *   - Piper、Sherpa-ONNX 等本地引擎
 */

/** 音频输出：统一抽象，兼容播放、发送、保存。 */
export interface AudioOutput {
  /** MIME 类型，如 'audio/mpeg'、'audio/wav'、'audio/ogg' */
  mimeType: string
  /** 音频二进制数据 */
  data: ArrayBuffer
  /** 可选元信息 */
  metadata?: {
    sampleRate?: number
    channels?: number
    durationMs?: number
  }
}

/** 合成选项 */
export interface TTSSynthesizeOptions {
  /** 音色 / 说话人标识（provider 特定） */
  voice?: string
  /** 语速倍率，1.0 为正常 */
  rate?: number
  /** 音调倍率，1.0 为正常 */
  pitch?: number
  language?: string
  /** provider 特定参数透传（不校验） */
  [key: string]: unknown
}

/** 流式音频块 */
export interface AudioChunk {
  /** 音频数据（增量块或累积缓冲） */
  data: ArrayBuffer
  mimeType?: string
  /** 是否为最后一块 */
  final?: boolean
}

/**
 * TTS Provider 抽象接口：text → audio。
 *
 * 实现示例（edge-tts）：
 *   import { TTSProvider } from 'dsh-voice-runtime/providers/tts/provider'
 *   export const edgeTtsProvider: TTSProvider = {
 *     id: 'edge-tts',
 *     async synthesize(text, options) { /* 调用 Edge TTS 获取音频 *\/ },
 *   }
 */
export interface TTSProvider {
  /** provider 唯一标识，如 'edge-tts'、'cosyvoice'、'openai-tts' */
  readonly id: string
  /** 显示名（可选） */
  readonly displayName?: string
  /** 一次性合成：text → audio */
  synthesize(text: string, options?: TTSSynthesizeOptions): Promise<AudioOutput>
  /** 可选：流式合成（增量返回音频块）。不实现可省略。 */
  synthesizeStream?(text: string, options?: TTSSynthesizeOptions): AsyncIterable<AudioChunk>
}
