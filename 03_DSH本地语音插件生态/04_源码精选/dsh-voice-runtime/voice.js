import { createUserMessage } from './lib/dsh-llm.js'
import { MockASRProvider } from './providers/asr/mock.js'
import { MockTTSProvider } from './providers/tts/mock.js'
import { MockMicrophoneProvider } from './providers/microphone/mock.js'
import { MockSpeakerProvider } from './providers/speaker/mock.js'
import { MockVADProvider } from './providers/vad/mock.js'
import { createOrchestrator } from './orchestrator/orchestrator.js'
import { registerVoiceCommand } from './commands/voice-command.js'
import { TTSManager } from './providers/tts/manager.js'
import { registerVoiceUI } from './ui/voice-button.js'
import { FasterWhisperProvider } from './providers/asr/faster-whisper/provider.js'
import { LocalTTSProvider } from './providers/tts/local.js'
import { NativeMicrophoneRecorder } from './providers/microphone/native.js'
import { TYPERT } from './typert.host.js'
import { writeFile, mkdir } from 'node:fs/promises'

export const name = 'dsh-voice-runtime'

export function apply(ctx) {
  ctx.logger.info('Voice Runtime initialized')

  // ── F. Realtime Voice State Machine ────────────────────────────────
  const VALID_TRANSITIONS = {
    IDLE: ['LISTENING'],
    LISTENING: ['LISTENING', 'PROCESSING', 'INTERRUPTED'],
    PROCESSING: ['SPEAKING', 'INTERRUPTED', 'IDLE'],
    SPEAKING: ['IDLE', 'INTERRUPTED', 'LISTENING'],
    INTERRUPTED: ['LISTENING', 'IDLE'],
  }
  let voiceState = 'IDLE'
  let lastAudioInput

  function setVoiceState(next, source) {
    const previous = voiceState
    const allowed = VALID_TRANSITIONS[previous] ?? []
    if (!allowed.includes(next)) {
      ctx.logger.warn(`[voice-runtime] invalid state transition ${previous} -> ${next} (source=${source})`)
      return false
    }
    voiceState = next
    ctx.emit('voice/state', { state: next, previous, source, at: Date.now() })
    ctx.logger.info(`[voice-runtime] state: ${previous} -> ${next} (${source})`)
    return true
  }

  ctx.on('voice/start', () => {
    setVoiceState('LISTENING', 'voice/start')
  })
  ctx.on('voice/audio', (payload) => {
    if (payload?.input) lastAudioInput = payload.input
    if (voiceState === 'LISTENING') {
      setVoiceState('LISTENING', 'voice/audio')
    } else {
      ctx.logger.warn(`[voice-runtime] voice/audio while ${voiceState} ignored`)
    }
  })
  ctx.on('voice/end', () => {
    setVoiceState('PROCESSING', 'voice/end')
  })
  ctx.on('voice/interrupt', (payload = {}) => {
    setVoiceState('INTERRUPTED', `voice/interrupt${payload.reason ? `:${payload.reason}` : ''}`)
  })

  // ── C. session binding ─────────────────────────────────────────────
  let activeAgentId

  function bindVoiceAgent(agentId) {
    activeAgentId = agentId
    ctx.logger.info(`[voice-runtime] bound to agent ${agentId}`)
  }

  function resolveAgent() {
    if (activeAgentId === undefined) {
      const agent = ctx.agents?.roots()?.at(-1)
      if (agent) {
        activeAgentId = agent.id
        ctx.logger.info(`[voice-runtime] auto-bound to agent ${agent.id}`)
      }
    }
    return activeAgentId === undefined ? undefined : ctx.agents?.get(activeAgentId)
  }

  // ── A. voice/input → Agent ─────────────────────────────────────────
  ctx.on('voice/input', (payload) => {
    const text = payload?.text ?? ''
    if (!text) {
      ctx.logger.warn('[voice-runtime] voice/input with empty text ignored')
      return
    }
    ctx.logger.info(`[voice-runtime] voice/input -> "${text}"`)

    const agent = resolveAgent()
    if (!agent) {
      ctx.logger.warn('[voice-runtime] no bound live agent; voice/input dropped')
      return
    }

    const message = createUserMessage({
      content: [{ type: 'text', text }],
      source: { kind: 'user', plugin: 'dsh-voice-runtime' },
    })
    agent.followup(message)
    ctx.logger.info(`[voice-runtime] followup sent to agent ${agent.id}`)
  })

  // ── B. Agent → voice/output ────────────────────────────────────────
  ctx.on('session/event', (session, event) => {
    if (activeAgentId === undefined) return
    if (session.id !== activeAgentId) return

    if (event.type === 'assistant/chunk') {
      const chunk = event.data?.chunk
      if (chunk?.type === 'text-delta' && chunk.text) {
        ctx.emit('voice/output/chunk', { text: chunk.text })
      }
      return
    }

    if (event.type === 'assistant/message') {
      const text = (event.data?.message?.content ?? [])
        .filter((block) => block.type === 'text')
        .map((block) => block.text ?? '')
        .join('')
      if (text) {
        if (voiceState === 'PROCESSING') setVoiceState('SPEAKING', 'voice/output/final')
        ctx.emit('voice/output/final', { text })
      }
    }
  })

  // ── D. Voice Provider Layer ────────────────────────────────────────
  const asrProviders = new Map()
  let activeASRId

  // TTS Manager：支持多 Provider + fallback
  const ttsManager = new TTSManager({
    fallback: {
      enabled: true,
      maxRetries: 1,
      retryDelayMs: 1000,
    },
  })

  function registerASRProvider(provider) {
    asrProviders.set(provider.id, provider)
    ctx.logger.info(`[voice-runtime] ASR provider registered: ${provider.id}`)
    if (activeASRId === undefined) activeASRId = provider.id
  }

  function registerTTSProvider(provider, config) {
    const providerConfig = config ?? {
      priority: ttsManager.getProviders().length + 1,
      enabled: true,
    }
    ttsManager.register(provider, providerConfig)
    ctx.logger.info(`[voice-runtime] TTS provider registered: ${provider.id} (priority: ${providerConfig.priority})`)
  }

  function setActiveASR(id) {
    if (!asrProviders.has(id)) {
      ctx.logger.warn(`[voice-runtime] unknown ASR provider: ${id}`)
      return false
    }
    activeASRId = id
    ctx.logger.info(`[voice-runtime] active ASR provider -> ${id}`)
    return true
  }

  function setActiveTTS(id) {
    if (!ttsManager.getProvider(id)) {
      ctx.logger.warn(`[voice-runtime] unknown TTS provider: ${id}`)
      return false
    }
    ttsManager.setDefaultProvider(id)
    ctx.logger.info(`[voice-runtime] active TTS provider -> ${id}`)
    return true
  }

  function registerMockASR() {
    registerASRProvider(new MockASRProvider())
    setActiveASR('mock-asr')
  }

  function registerMockTTS() {
    registerTTSProvider(new MockTTSProvider(), { priority: 100, enabled: true })
    setActiveTTS('mock-tts')
  }

  async function asrTranscribe(input, options) {
    const provider = activeASRId === undefined ? undefined : asrProviders.get(activeASRId)
    if (!provider) {
      throw new Error('[voice-runtime] no active ASR provider (register via ctx.voice.asr.register)')
    }
    const result = await provider.transcribe(input, options)
    ctx.emit('voice/asr/result', { provider: provider.id, text: result.text, confidence: result.confidence })
    return result
  }

  function asrTranscribeStream(input, callbacks, options) {
    const provider = activeASRId === undefined ? undefined : asrProviders.get(activeASRId)
    if (!provider) {
      throw new Error('[voice-runtime] no active ASR provider (register via ctx.voice.asr.register)')
    }
    if (!provider.transcribeStream) {
      throw new Error(`[voice-runtime] provider ${provider.id} does not support transcribeStream`)
    }
    return provider.transcribeStream(input, callbacks, options)
  }

  async function ttsSynthesize(text, options) {
    const audio = await ttsManager.synthesize(text, options)
    ctx.emit('voice/tts/result', { provider: 'tts-manager', text, mimeType: audio.mimeType })
    return audio
  }

  // ── D2. VAD Provider Layer ────────────────────────────────────────
  const vadProviders = new Map()
  let activeVADId

  function registerVADProvider(provider) {
    vadProviders.set(provider.id, provider)
    ctx.logger.info(`[voice-runtime] VAD provider registered: ${provider.id}`)
    if (activeVADId === undefined) activeVADId = provider.id
  }

  function setActiveVAD(id) {
    if (!vadProviders.has(id)) {
      ctx.logger.warn(`[voice-runtime] unknown VAD provider: ${id}`)
      return false
    }
    activeVADId = id
    ctx.logger.info(`[voice-runtime] active VAD provider -> ${id}`)
    return true
  }

  function registerMockVAD() {
    registerVADProvider(new MockVADProvider())
    setActiveVAD('mock-vad')
  }

  function vadDetect(input, options) {
    const provider = activeVADId === undefined ? undefined : vadProviders.get(activeVADId)
    if (!provider) {
      throw new Error('[voice-runtime] no active VAD provider (register via ctx.voice.vad.register)')
    }
    return provider.detect(input, options)
  }

  // ── E. Audio Device Layer ──────────────────────────────────────────
  const micProviders = new Map()
  const speakerProviders = new Map()
  let activeMicId
  let activeSpeakerId

  function registerMicrophoneProvider(provider) {
    micProviders.set(provider.id, provider)
    ctx.logger.info(`[voice-runtime] microphone provider registered: ${provider.id}`)
    if (activeMicId === undefined) activeMicId = provider.id
  }

  function registerSpeakerProvider(provider) {
    speakerProviders.set(provider.id, provider)
    ctx.logger.info(`[voice-runtime] speaker provider registered: ${provider.id}`)
    if (activeSpeakerId === undefined) activeSpeakerId = provider.id
  }

  function setActiveMic(id) {
    if (!micProviders.has(id)) {
      ctx.logger.warn(`[voice-runtime] unknown microphone provider: ${id}`)
      return false
    }
    activeMicId = id
    ctx.logger.info(`[voice-runtime] active microphone provider -> ${id}`)
    return true
  }

  function setActiveSpeaker(id) {
    if (!speakerProviders.has(id)) {
      ctx.logger.warn(`[voice-runtime] unknown speaker provider: ${id}`)
      return false
    }
    activeSpeakerId = id
    ctx.logger.info(`[voice-runtime] active speaker provider -> ${id}`)
    return true
  }

  function registerMockMic() {
    registerMicrophoneProvider(new MockMicrophoneProvider())
    setActiveMic('mock-mic')
  }

  function registerMockSpeaker() {
    registerSpeakerProvider(new MockSpeakerProvider())
    setActiveSpeaker('mock-speaker')
  }

  async function micCaptureOnce(options) {
    const provider = activeMicId === undefined ? undefined : micProviders.get(activeMicId)
    if (!provider) {
      throw new Error('[voice-runtime] no active microphone provider (register via ctx.voice.mic.register)')
    }
    return await new Promise((resolve, reject) => {
      provider
        .start(options, (input) => {
          void provider.stop().catch(() => {})
          resolve(input)
        })
        .catch(reject)
    })
  }

  async function speakerPlay(output, options) {
    const provider = activeSpeakerId === undefined ? undefined : speakerProviders.get(activeSpeakerId)
    if (!provider) {
      throw new Error('[voice-runtime] no active speaker provider (register via ctx.voice.speaker.register)')
    }
    await provider.play(output, options)
  }

  async function captureAndTranscribe(options) {
    const input = await micCaptureOnce(options)
    return asrTranscribe(input, options)
  }

  // ── 测试函数 ───────────────────────────────────────────────────────
  function simulateVoiceInput(text) {
    ctx.logger.info(`[voice-runtime] simulateVoiceInput -> "${text}"`)
    void ctx.emit('voice/input', { text })
  }

  function simulateVoiceOutput(text) {
    ctx.logger.info(`[voice-runtime] simulateVoiceOutput -> "${text}"`)
    void ctx.emit('voice/output/final', { text })
  }

  // ── G. Voice Orchestrator Layer ──────────────────────────────────
  const orchestrator = createOrchestrator(ctx)

  // ── H. Voice Command Entry ──────────────────────────────────────
  registerVoiceCommand(ctx)

  // ── I. Voice UI Slot Registration ────────────────────────────────
  registerVoiceUI(ctx)

  // ── J. Real Provider Registration ─────────────────────────────────
  // 仅在真实 DSH Host 环境注册真实 ASR/TTS，避免污染 verify.js 等
  // mock-context 测试的 provider 注册行为。DSH host 进程设置 DSH_HOME。
  let isRealHost = false
  try { isRealHost = typeof process !== 'undefined' && !!process.env.DSH_HOME } catch {}
  if (isRealHost) {
    // 注册真实 ASR（FasterWhisper，本地离线）与 TTS（macOS say，离线）。
    // Mock 保留在 TTSManager 兜底（优先级最低）。
    try {
      registerASRProvider(new FasterWhisperProvider())
      ctx.logger.info('[voice-runtime] registered faster-whisper ASR provider')
    } catch (err) {
      ctx.logger.warn(`[voice-runtime] faster-whisper registration failed: ${err.message}`)
    }
    try {
      registerTTSProvider(new LocalTTSProvider(), { priority: 1, enabled: true })
      ctx.logger.info('[voice-runtime] registered local-tts (macOS say) TTS provider')
    } catch (err) {
      ctx.logger.warn(`[voice-runtime] local-tts registration failed: ${err.message}`)
    }
    registerMockTTS()
  }

  // ── K. Voice RPC Service (Typert) ────────────────────────────────
  // client 端经 ctx.remote.voiceRpc.recognize({wavBase64}) 调用 host 语音识别；
  // 并可用 recordStart / recordStop 触发宿主端（Swift/AVFoundation）录音，
  // 绕开 DSH Desktop 拒绝的浏览器 media 权限（getUserMedia 会被宿主拒绝）。
  const nativeMic = new NativeMicrophoneRecorder()
  nativeMic.onError = (msg) => ctx.logger.warn(`[voice-runtime] native-mic: ${msg}`)

  const voiceRpcService = {
    async recognize(input) {
      const data = input?.wavBase64 ?? input?.audioBase64
      if (!data) return { text: '', provider: 'none', confidence: 0 }
      // 透传客户端的 mimeType（浏览器 MediaRecorder 产 webm/opus，Swift 录音产 wav）。
      let mimeType = String(input?.mimeType ?? input?.format ?? '').toLowerCase()
      if (!mimeType) mimeType = 'audio/wav'
      if (!mimeType.startsWith('audio/')) mimeType = `audio/${mimeType}`
      const audioInput = {
        mimeType,
        data: Buffer.from(data, 'base64').buffer,
        metadata: { source: 'rpc' },
      }
      // 调试：把宿主收到的最新音频原样落盘 + 把 ASR 完整结果写入 meta.json。
      // 这样一次录音就能拿到：mimeType、扩展名、字节数、ASR 耗时、ASR 返回/异常。
      let ext = 'wav'
      const dbgDir = '/tmp/dsh-voice-runtime-debug'
      try {
        ext = mimeType.includes('webm') ? 'webm'
          : mimeType.includes('ogg') ? 'ogg'
          : mimeType.includes('mp3') ? 'mp3'
          : 'wav'
        await mkdir(dbgDir, { recursive: true })
        await writeFile(`${dbgDir}/last-input.${ext}`, Buffer.from(audioInput.data))
      } catch (dbgErr) {
        ctx.logger.warn(`[voice-runtime] debug save failed: ${dbgErr.message}`)
      }
      const meta = {
        receivedAt: new Date().toISOString(),
        rawInputKeys: input ? Object.keys(input) : [],
        inputMimeType: input?.mimeType ?? null,
        inputFormat: input?.format ?? null,
        resolvedMimeType: mimeType,
        savedAs: `${ext}`,
        byteLength: audioInput.data.byteLength,
        language: input?.language ?? null,
      }
      let result, err
      const t0 = Date.now()
      try {
        result = await asrTranscribe(audioInput, { language: input?.language })
      } catch (e) {
        err = e
      }
      meta.asrDurationMs = Date.now() - t0
      if (err) {
        meta.asrError = err.message
        meta.asrStack = String(err.stack || '').split('\n').slice(0, 3).join(' | ')
      } else if (result) {
        meta.asrText = result.text ?? ''
        meta.asrTextLength = (result.text || '').length
        meta.asrConfidence = result.confidence
        meta.asrMeta = result.meta
        meta.asrSegmentCount = Array.isArray(result.segments) ? result.segments.length : 0
      }
      try {
        await writeFile(`${dbgDir}/last-input.meta.json`, JSON.stringify(meta, null, 2))
      } catch {}
      if (err) {
        ctx.logger.error(`[voice-runtime] recognize failed: ${err.message}`)
        return { text: '', provider: 'none', confidence: 0, error: err.message }
      }
      return { text: result.text, confidence: result.confidence, provider: result.meta?.provider ?? 'asr' }
    },

    /** 宿主端开始录音（Swift/AVFoundation）。 */
    async recordStart(input = {}) {
      if (nativeMic.isRecording()) {
        ctx.logger.warn('[voice-runtime] recordStart ignored: already recording')
        return { started: false, error: 'already recording' }
      }
      setVoiceState('LISTENING', 'recordStart')
      try {
        const rec = await nativeMic.start()
        ctx.logger.info('[voice-runtime] native mic recording started')
        return { started: true, recordingId: rec.recordingId }
      } catch (err) {
        ctx.logger.error(`[voice-runtime] recordStart failed: ${err.message}`)
        setVoiceState('IDLE', 'recordStart-error')
        return { started: false, error: err.message }
      }
    },

    /** 宿主端停止录音 → FasterWhisper 识别 → 返回文本。 */
    async recordStop(input = {}) {
      if (!nativeMic.isRecording()) {
        return { text: '', provider: 'none', confidence: 0, error: 'not recording' }
      }
      setVoiceState('PROCESSING', 'recordStop')
      try {
        const audio = await nativeMic.stop()
        if (!audio || !audio.data || audio.data.byteLength < 44) {
          setVoiceState('IDLE', 'recordStop-empty')
          return { text: '', provider: 'none', confidence: 0, error: 'no audio captured' }
        }
        ctx.logger.info(`[voice-runtime] captured ${audio.data.byteLength} bytes wav, transcribing…`)
        const result = await asrTranscribe(audio, { language: input?.language })
        setVoiceState('IDLE', 'recordStop-done')
        if (!result.text) {
          // 录到静音/无语音 → 反馈明确错误，便于定位麦克风权限或采集问题。
          ctx.logger.warn('[voice-runtime] ASR returned empty text (possible mic-silence/permission issue)')
          return { text: '', confidence: result.confidence, provider: result.meta?.provider ?? 'asr', error: 'no speech recognized (empty result)' }
        }
        return { text: result.text, confidence: result.confidence, provider: result.meta?.provider ?? 'asr' }
      } catch (err) {
        ctx.logger.error(`[voice-runtime] recordStop failed: ${err.message}`)
        setVoiceState('IDLE', 'recordStop-error')
        return { text: '', provider: 'none', confidence: 0, error: err.message }
      }
    },

    /** 中断录音（丢弃当前片段）。 */
    async recordCancel() {
      await nativeMic.dispose()
      setVoiceState('IDLE', 'recordCancel')
      return { cancelled: true }
    },
  }
  try {
    Object.defineProperty(voiceRpcService, 'typertRemote', {
      configurable: false,
      enumerable: false,
      writable: false,
      value: { service: voiceRpcService, serviceKey: 'voiceRpc', namespace: 'voiceRpc' },
    })
    ctx.provide('voiceRpc', voiceRpcService)
    // 手动注册 Typert 清单（typert-loader 对 link 安装的包解析失败，
    // 这里用文档支持的 ctx.typert.register 确保 host 端 voiceRpc 端点存在）。
    try {
      const typert = ctx.get('typert')
      if (typert && typeof typert.register === 'function') {
        typert.register(TYPERT)
      }
    } catch (err) {
      // 可能 typert-loader 已自动注册（真实安装时），忽略重复注册错误。
    }
  } catch (err) {
    ctx.logger.warn(`[voice-runtime] voiceRpc provide failed: ${err.message}`)
  }

  const voiceApi = {
    bindVoiceAgent,
    simulateVoiceInput,
    simulateVoiceOutput,
    get activeAgentId() {
      return activeAgentId
    },
    state: {
      get current() {
        return voiceState
      },
      enter: setVoiceState,
      transitions: VALID_TRANSITIONS,
    },
    asr: {
      register: registerASRProvider,
      registerMock: registerMockASR,
      setActive: setActiveASR,
      transcribe: asrTranscribe,
      transcribeStream: asrTranscribeStream,
      get activeId() {
        return activeASRId
      },
      get list() {
        return [...asrProviders.keys()]
      },
    },
    tts: {
      register: registerTTSProvider,
      registerMock: registerMockTTS,
      setActive: setActiveTTS,
      synthesize: ttsSynthesize,
      get activeId() {
        return ttsManager.getDefaultProvider()?.id
      },
      get list() {
        return ttsManager.getProviders().map(p => p.provider.id)
      },
      manager: ttsManager,
    },
    vad: {
      register: registerVADProvider,
      registerMock: registerMockVAD,
      setActive: setActiveVAD,
      detect: vadDetect,
      get activeId() {
        return activeVADId
      },
      get list() {
        return [...vadProviders.keys()]
      },
    },
    mic: {
      register: registerMicrophoneProvider,
      registerMock: registerMockMic,
      setActive: setActiveMic,
      captureOnce: micCaptureOnce,
      get activeId() {
        return activeMicId
      },
      get list() {
        return [...micProviders.keys()]
      },
    },
    speaker: {
      register: registerSpeakerProvider,
      registerMock: registerMockSpeaker,
      setActive: setActiveSpeaker,
      play: speakerPlay,
      get activeId() {
        return activeSpeakerId
      },
      get list() {
        return [...speakerProviders.keys()]
      },
    },
    captureAndTranscribe,
    orchestrator,
  }

  // Register voice API as a cordis service
  try {
    ctx.reflect.provide('voice', voiceApi)
  } catch {
    // Fallback: set directly (works in non-fiber contexts)
    ctx.voice = voiceApi
  }

  // 插件卸载 / 宿主退出时，停止可能仍在进行的宿主端录音，避免 swift 子进程残留。
  ctx.on('dispose', () => {
    nativeMic.dispose().catch(() => {})
  })
}
