/**
 * ASR（自动语音识别）Provider 抽象层。
 *
 * Voice Runtime 只依赖本接口，不依赖任何具体实现。
 * 未来通过实现本接口即可接入（运行时零修改）：
 *   - faster-whisper（本地）
 *   - FunASR（本地 / 服务端）
 *   - OpenAI Whisper / 云端 ASR
 *   - Sherpa-ONNX、Vosk 等本地引擎
 */

/** 音频输入：统一抽象，兼容麦克风、文件、流、远程 URL 等来源。 */
export interface AudioInput {
  /** MIME 类型，如 'audio/webm;codecs=opus'、'audio/wav'、'audio/mp3' */
  mimeType: string
  /** 音频二进制数据 */
  data: ArrayBuffer
  /** 可选元信息 */
  metadata?: {
    /** 采样率（Hz） */
    sampleRate?: number
    /** 声道数 */
    channels?: number
    /** 时长（毫秒） */
    durationMs?: number
    /** 来源标记，供 provider 选择解码路径 */
    source?: 'blob' | 'file' | 'stream' | 'url'
  }
}

/** 时间戳对齐的分段识别结果 */
export interface ASRSegment {
  startMs: number
  endMs: number
  text: string
  /** 置信度（0..1） */
  confidence?: number
}

/** 一次 ASR 识别的结构化结果 */
export interface ASRResult {
  /** 识别出的完整文本 */
  text: string
  /** 整体置信度（0..1，可选） */
  confidence?: number
  /** 分段结果（可选） */
  segments?: ASRSegment[]
  /** provider 附加信息（语言、耗时、模型名等，可选） */
  meta?: Record<string, unknown>
}

/** 识别选项 */
export interface ASRTranscribeOptions {
  language?: string
  /** 是否启用标点/格式化 */
  punctuation?: boolean
  /** provider 特定参数透传（不校验） */
  [key: string]: unknown
}

/** 流式识别回调 */
export interface ASRStreamCallbacks {
  /** 增量部分文本；isFinal 指示该段是否定稿 */
  onPartial?: (text: string, isFinal?: boolean) => void
  /** 完整结果 */
  onFinal?: (result: ASRResult) => void
  onError?: (error: Error) => void
}

/**
 * ASR Provider 抽象接口：audio → text。
 *
 * 实现示例（faster-whisper）：
 *   import { ASRProvider } from 'dsh-voice-runtime/providers/asr/provider'
 *   export const fasterWhisperProvider: ASRProvider = {
 *     id: 'faster-whisper',
 *     async transcribe(input) { /* 本地 Whisper 推理 *\/ },
 *   }
 */
export interface ASRProvider {
  /** provider 唯一标识，如 'faster-whisper'、'fun-asr'、'openai-whisper' */
  readonly id: string
  /** 显示名（可选） */
  readonly displayName?: string
  /** 一次性识别：audio → text */
  transcribe(input: AudioInput, options?: ASRTranscribeOptions): Promise<ASRResult>
  /** 可选：流式识别（增量返回部分文本）。不实现可省略。 */
  transcribeStream?(
    input: AudioInput,
    callbacks: ASRStreamCallbacks,
    options?: ASRTranscribeOptions,
  ): Promise<void> | void
}
