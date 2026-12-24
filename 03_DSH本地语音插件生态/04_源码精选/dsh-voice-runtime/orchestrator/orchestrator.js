// ── Voice Orchestrator ─────────────────────────────────────────────
// 事件驱动的语音生命周期协调层（v0.11）。
// 职责：监听 voice/start|audio|end|output/final|interrupt 事件，
// 协调 mic → ASR → voice/input → agent → voice/output/final → TTS → speaker。
// 支持 Streaming ASR（v0.10）和 Barge-in 打断（v0.11）。
// ──────────────────────────────────────────────────────────────────

/**
 * @param {import('@deepseek-ai/cordis').Context} ctx
 * @returns {import('./orchestrator.d.ts').VoiceOrchestrator}
 */
export function createOrchestrator(ctx) {
  // ── 内部状态 ────────────────────────────────────────────────────
  let status = 'idle'          // 'idle' | 'listening' | 'processing' | 'speaking' | 'interrupted'
  let micActive = false
  const audioChunks = []       // LISTENING 期间缓存的 AudioInput[]
  let lastAudioInput           // 最新一个 AudioInput（单次捕获场景）

  // ── Streaming ASR 状态（v0.10） ─────────────────────────────────
  let streamingEnabled = false
  let currentStream = null
  let cachedPartials = []
  let lastPartialText = ''

  // ── Barge-in 状态（v0.11） ─────────────────────────────────────
  let currentTTSAbort = null   // 当前 TTS 任务的 abort controller
  let interruptCount = 0       // 中断计数（用于多次 interrupt 安全）

  // ── 事件订阅句柄（用于 cleanup） ────────────────────────────────
  const handles = []

  // ── 辅助：安全 await 异步操作 ────────────────────────────────────
  function safeAwait(promise, label) {
    return promise.catch((err) => {
      ctx.logger.warn(`[orchestrator] ${label} failed: ${err.message}`)
    })
  }

  // ── 辅助：启动 Streaming ASR ────────────────────────────────────
  function startStreamingASR(input) {
    if (!streamingEnabled) return false

    const asrProvider = ctx.voice?.asr
    if (!asrProvider?.activeId) {
      ctx.logger.warn('[orchestrator] no active ASR provider for streaming')
      return false
    }

    ctx.logger.info(`[orchestrator] starting streaming ASR (provider: ${asrProvider.activeId})`)

    cachedPartials = []
    lastPartialText = ''

    try {
      currentStream = asrProvider.transcribeStream(input, {
        onPartial: (text, isFinal) => {
          ctx.logger.info(`[orchestrator] streaming partial: "${text}" (isFinal=${isFinal})`)
          lastPartialText = text
          cachedPartials.push({ text, isFinal, timestamp: Date.now() })
          ctx.emit('voice/streaming/partial', { text, isFinal })
        },
        onFinal: (result) => {
          ctx.logger.info(`[orchestrator] streaming final: "${result.text}"`)
          cachedPartials.push({ text: result.text, isFinal: true, timestamp: Date.now() })
          ctx.emit('voice/streaming/final', result)
        },
        onError: (error) => {
          ctx.logger.error(`[orchestrator] streaming error: ${error.message}`)
          currentStream = null
          ctx.emit('voice/streaming/error', { error })
        },
      })
      return true
    } catch (err) {
      ctx.logger.error(`[orchestrator] failed to start streaming: ${err.message}`)
      return false
    }
  }

  // ── 辅助：取消 Streaming ASR ────────────────────────────────────
  function cancelStreaming() {
    if (currentStream) {
      try {
        currentStream.cancel()
        ctx.logger.info('[orchestrator] streaming cancelled')
      } catch (err) {
        ctx.logger.warn(`[orchestrator] cancel streaming failed: ${err.message}`)
      }
      currentStream = null
    }
  }

  // ── 辅助：停止 Speaker 播放（v0.11 Barge-in） ───────────────────
  function stopSpeaker() {
    const speakerId = ctx.voice?.speaker?.activeId
    if (!speakerId) return

    // 尝试调用 provider.stop()（如果存在）
    try {
      const provider = ctx.voice?.speaker
      if (provider && typeof provider.stop === 'function') {
        provider.stop()
        ctx.logger.info('[orchestrator] speaker stopped')
      }
    } catch (err) {
      ctx.logger.warn(`[orchestrator] stop speaker failed: ${err.message}`)
    }
  }

  // ── 辅助：取消 TTS 任务（v0.11 Barge-in） ──────────────────────
  function cancelTTS() {
    if (currentTTSAbort) {
      try {
        currentTTSAbort.abort()
        ctx.logger.info('[orchestrator] TTS task cancelled')
      } catch (err) {
        ctx.logger.warn(`[orchestrator] cancel TTS failed: ${err.message}`)
      }
      currentTTSAbort = null
    }
  }

  // ── 辅助：Agent 生成取消（v0.11 Barge-in 预留） ─────────────────
  function cancelAgent() {
    // 预留：agent.cancel() 接口
    // 当前 DSH Agent 可能不支持取消，仅记录日志
    ctx.logger.info('[orchestrator] agent cancel requested (placeholder)')
  }

  // ── 1. voice/start → 启动麦克风采集 ─────────────────────────────
  handles.push(
    ctx.on('voice/start', async () => {
      if (status === 'listening') {
        ctx.logger.warn('[orchestrator] already listening, voice/start ignored')
        return
      }
      status = 'listening'
      audioChunks.length = 0
      lastAudioInput = undefined
      interruptCount = 0
      ctx.logger.info('[orchestrator] LISTENING started')

      const micId = ctx.voice?.mic?.activeId
      if (!micId) {
        ctx.logger.warn('[orchestrator] no active microphone provider, voice/start ignored')
        return
      }
    })
  )

  // ── 2. voice/audio → 缓存音频 + Streaming ASR ──────────────────
  handles.push(
    ctx.on('voice/audio', (payload) => {
      if (status !== 'listening') {
        ctx.logger.warn(`[orchestrator] voice/audio while ${status}, ignored`)
        return
      }
      const input = payload?.input
      if (input) {
        audioChunks.push(input)
        lastAudioInput = input
        ctx.logger.info(`[orchestrator] cached audio chunk #${audioChunks.length} (${input.mimeType})`)

        if (streamingEnabled && !currentStream) {
          startStreamingASR(input)
        }
      }
    })
  )

  // ── 3. voice/end → 停止采集 → ASR → voice/input ─────────────────
  handles.push(
    ctx.on('voice/end', async () => {
      ctx.logger.info(`[orchestrator] voice/end received, current status: ${status}`)
      if (status !== 'listening') {
        ctx.logger.warn(`[orchestrator] voice/end while ${status}, ignored`)
        return
      }
      status = 'processing'
      ctx.logger.info('[orchestrator] PROCESSING: voice/end received')

      const micId = ctx.voice?.mic?.activeId
      if (micId && micActive) {
        micActive = false
        ctx.logger.info('[orchestrator] microphone stopped')
      }

      // Streaming 模式
      if (streamingEnabled && currentStream) {
        cancelStreaming()
        const text = lastPartialText || cachedPartials.map(p => p.text).join('')
        if (text) {
          ctx.logger.info(`[orchestrator] streaming result: "${text}"`)
          ctx.emit('voice/input', { text })
        } else {
          ctx.logger.warn('[orchestrator] streaming produced no text, aborting')
          status = 'idle'
        }
        return
      }

      // 非 Streaming 模式
      const input = lastAudioInput
      if (!input) {
        ctx.logger.warn('[orchestrator] no audio input for ASR, aborting')
        status = 'idle'
        return
      }

      try {
        const result = await ctx.voice.asr.transcribe(input)
        ctx.logger.info(`[orchestrator] ASR result: "${result.text}" (confidence=${result.confidence})`)
        ctx.emit('voice/input', { text: result.text })
      } catch (err) {
        ctx.logger.error(`[orchestrator] ASR failed: ${err.message}`)
        status = 'idle'
      }
    })
  )

  // ── 4. voice/output/final → TTS → speaker（支持 Barge-in） ──────
  handles.push(
    ctx.on('voice/output/final', async (payload) => {
      if (status === 'processing' || ctx.voice.state.current === 'processing') {
        status = 'speaking'
      }
      if (status !== 'speaking') {
        ctx.logger.warn(`[orchestrator] voice/output/final while ${status}, ignored`)
        return
      }
      ctx.logger.info('[orchestrator] SPEAKING: synthesizing TTS')

      const text = payload?.text
      if (!text) {
        ctx.logger.warn('[orchestrator] empty text in voice/output/final')
        return
      }

      // 创建 abort controller 用于 Barge-in
      const abortController = { aborted: false, abort: () => { abortController.aborted = true } }
      currentTTSAbort = abortController

      try {
        const audio = await ctx.voice.tts.synthesize(text)
        if (abortController.aborted) {
          ctx.logger.info('[orchestrator] TTS aborted by barge-in')
          return
        }
        ctx.logger.info(`[orchestrator] TTS synthesized: ${audio.mimeType}`)

        await ctx.voice.speaker.play(audio)
        if (abortController.aborted) {
          ctx.logger.info('[orchestrator] playback aborted by barge-in')
          return
        }
        ctx.logger.info('[orchestrator] playback completed')
      } catch (err) {
        if (!abortController.aborted) {
          ctx.logger.error(`[orchestrator] TTS/speaker failed: ${err.message}`)
          status = 'idle'
        }
      } finally {
        currentTTSAbort = null
      }
    })
  )

  // ── 5. voice/interrupt → Barge-in 打断（v0.11） ─────────────────
  handles.push(
    ctx.on('voice/interrupt', async (payload) => {
      interruptCount++
      ctx.logger.info(`[orchestrator] INTERRUPTED (#${interruptCount}): ${payload?.reason ?? ''}`)

      // 1. 停止 Speaker 播放
      stopSpeaker()

      // 2. 取消 TTS 任务
      cancelTTS()

      // 3. 取消 Streaming ASR
      cancelStreaming()

      // 4. Agent 生成取消（预留接口）
      cancelAgent()

      // 5. 状态进入 INTERRUPTED
      status = 'interrupted'
    })
  )

  // ── 公开 API ────────────────────────────────────────────────────
  return {
    /**
     * 启动一轮语音交互（IDLE/INTERRUPTED → LISTENING）
     */
    start() {
      ctx.emit('voice/start', {})
    },

    /**
     * 结束当前录音（LISTENING → PROCESSING）
     */
    stop() {
      ctx.emit('voice/end', {})
    },

    /**
     * 打断（任意状态 → INTERRUPTED）
     */
    interrupt(reason) {
      ctx.emit('voice/interrupt', { reason })
    },

    /**
     * 当前状态
     */
    get status() {
      return status
    },

    /**
     * 播放完成通知接口
     */
    onPlaybackFinished() {
      ctx.voice.state.enter('IDLE', 'orchestrator/playback-finished')
      status = 'idle'
      ctx.logger.info('[orchestrator] playback finished, state -> IDLE')
    },

    /**
     * 获取缓存的音频数据
     */
    getAudioChunks() {
      return [...audioChunks]
    },

    /**
     * 获取最新一个 AudioInput
     */
    getLastAudioInput() {
      return lastAudioInput
    },

    // ── Streaming API（v0.10） ────────────────────────────────────

    setStreamingMode(enabled) {
      streamingEnabled = !!enabled
      ctx.logger.info(`[orchestrator] streaming mode: ${streamingEnabled ? 'enabled' : 'disabled'}`)
    },

    get streamingMode() {
      return streamingEnabled
    },

    getCachedPartials() {
      return [...cachedPartials]
    },

    getLastPartialText() {
      return lastPartialText
    },

    cancelStream() {
      cancelStreaming()
    },

    // ── Barge-in API（v0.11） ────────────────────────────────────

    /**
     * 获取中断次数
     */
    get interruptCount() {
      return interruptCount
    },

    /**
     * 重置中断计数
     */
    resetInterruptCount() {
      interruptCount = 0
    },

    /**
     * 销毁：移除所有事件监听
     */
    destroy() {
      cancelStreaming()
      cancelTTS()
      for (const h of handles) {
        if (typeof h === 'function') h()
        else if (h?.dispose) h.dispose()
      }
      handles.length = 0
    },
  }
}
