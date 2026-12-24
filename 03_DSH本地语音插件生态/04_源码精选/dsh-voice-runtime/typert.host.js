/**
 * dsh-voice-runtime 的 Host 面 Typert 清单。
 *
 * 由 typert-loader 通过 package.json 的 `./typert` export 自动扫描注册。
 * 客户端经 `ctx.remote.voiceRpc.*` 调用 host 侧语音能力。
 *
 * 当前提供：
 *   - voiceRpc/recognize：接收 base64 WAV 音频 → 返回识别文本。
 */

import { z } from 'zod'

// ── codecs ──────────────────────────────────────────────────────────
const recognizeInput = z.object({
  wavBase64: z.string().min(1),
  language: z.string().optional(),
  // 客户端传来的实际音频格式（避免 zod 默认 strip 掉未知字段）
  mimeType: z.string().optional(),
  format: z.string().optional(),
}).passthrough()

const recognizeResult = z.object({
  text: z.string(),
  confidence: z.number().optional(),
  provider: z.string(),
})

const recordStartResult = z.object({
  started: z.boolean(),
  recordingId: z.string().optional(),
  error: z.string().optional(),
})

const recordStopResult = z.object({
  text: z.string(),
  confidence: z.number().optional(),
  provider: z.string(),
  error: z.string().optional(),
})

const recordCancelResult = z.object({
  cancelled: z.boolean(),
})

const emptyInputCodec = { mode: 'strict', typeSymbol: 'dsh-voice-runtime#EmptyInput', schema: z.object({}).partial() }
const recognizeInputCodec = { mode: 'strict', typeSymbol: 'dsh-voice-runtime#RecognizeInput', schema: recognizeInput }
const recognizeResultCodec = { mode: 'strict', typeSymbol: 'dsh-voice-runtime#RecognizeResult', schema: recognizeResult }
const recordStartResultCodec = { mode: 'strict', typeSymbol: 'dsh-voice-runtime#RecordStartResult', schema: recordStartResult }
const recordStopResultCodec = { mode: 'strict', typeSymbol: 'dsh-voice-runtime#RecordStopResult', schema: recordStopResult }
const recordCancelResultCodec = { mode: 'strict', typeSymbol: 'dsh-voice-runtime#RecordCancelResult', schema: recordCancelResult }

export const TYPERT = {
  package: 'dsh-voice-runtime',
  face: 'host',
  schemas: [],
  invocations: [
    {
      id: 'dsh-voice-runtime#voiceRpc/recognize',
      service: 'voiceRpc',
      namespace: 'voiceRpc',
      method: 'recognize',
      invocation: { kind: 'direct' },
      parameters: [
        { name: 'input', wire: 'input', source: 'json', codec: recognizeInputCodec },
      ],
      result: recognizeResultCodec,
    },
    {
      id: 'dsh-voice-runtime#voiceRpc/recordStart',
      service: 'voiceRpc',
      namespace: 'voiceRpc',
      method: 'recordStart',
      invocation: { kind: 'direct' },
      parameters: [
        { name: 'input', wire: 'input', source: 'json', codec: emptyInputCodec },
      ],
      result: recordStartResultCodec,
    },
    {
      id: 'dsh-voice-runtime#voiceRpc/recordStop',
      service: 'voiceRpc',
      namespace: 'voiceRpc',
      method: 'recordStop',
      invocation: { kind: 'direct' },
      parameters: [
        { name: 'input', wire: 'input', source: 'json', codec: emptyInputCodec },
      ],
      result: recordStopResultCodec,
    },
    {
      id: 'dsh-voice-runtime#voiceRpc/recordCancel',
      service: 'voiceRpc',
      namespace: 'voiceRpc',
      method: 'recordCancel',
      invocation: { kind: 'direct' },
      parameters: [],
      result: recordCancelResultCodec,
    },
  ],
  model: {
    services: [
      {
        description: 'dsh-voice-runtime 语音服务 (voiceRpc)，提供语音识别等 host 侧语音能力。Voice runtime service (voiceRpc) exposing host-side voice capabilities.',
        summary: 'dsh-voice-runtime 语音服务 (dsh-voice-runtime voice service)。',
        tags: [],
        jsDoc: '/** dsh-voice-runtime 语音服务。dsh-voice-runtime voice service. */',
        key: 'voiceRpc',
        exportName: 'VoiceRpcService',
        members: [
          {
            kind: 'method',
            name: 'recognize',
            signature: 'recognize(input: { wavBase64: string, language?: string }): Promise<{ text: string, confidence?: number, provider: string }>',
            summary: '语音识别：base64 WAV → 文本。Speech recognition: base64 WAV → text.',
            jsDoc: '/**\n * 将 base64 编码的 WAV 音频识别为文本。\n * @param input - 包含 wavBase64 与可选 language。\n * @returns 识别文本与来源 provider。\n * Recognize a base64 WAV audio clip into text.\n * @param input - contains wavBase64 and optional language.\n * @returns recognized text and the source provider.\n */',
          },
          {
            kind: 'method',
            name: 'recordStart',
            signature: 'recordStart(input?: {}): Promise<{ started: boolean, recordingId?: string, error?: string }>',
            summary: '宿主端开始录音（绕开浏览器麦克风权限）。Start host-side recording.',
            jsDoc: '/**\n * 通过宿主端（Swift/AVFoundation）开始录音，绕开 DSH Desktop 拒绝的浏览器 media 权限。\n * @returns 是否成功开始录音。\n */',
          },
          {
            kind: 'method',
            name: 'recordStop',
            signature: 'recordStop(input?: { language?: string }): Promise<{ text: string, confidence?: number, provider: string, error?: string }>',
            summary: '停止录音并识别。Stop host-side recording and transcribe.',
            jsDoc: '/**\n * 停止宿主端录音，用 FasterWhisper 识别并返回文本。\n * @param input - 可选识别语言。\n * @returns 识别文本与来源 provider。\n */',
          },
          {
            kind: 'method',
            name: 'recordCancel',
            signature: 'recordCancel(): Promise<{ cancelled: boolean }>',
            summary: '中断当前录音并丢弃。Cancel current host-side recording.',
            jsDoc: '/**\n * 中断宿主端录音并丢弃当前音频片段。\n * @returns 是否已取消。\n */',
          },
        ],
        types: [],
      },
    ],
    events: [],
    objects: [],
  },
}

export default TYPERT
