// ── Voice Session Manager ──────────────────────────────────────────
// 管理一次完整的语音交互会话。
// 职责：协调 Microphone → ASR → Agent → TTS → Speaker 的完整流程。
// ──────────────────────────────────────────────────────────────────

/**
 * @param {import('@deepseek-ai/cordis').Context} ctx
 * @returns {import('./voice-session.js').VoiceSession}
 */
export function createVoiceSession(ctx) {
  let status = 'idle'
  let startTime = 0
  const listeners = []

  function setStatus(newStatus) {
    status = newStatus
    const labels = {
      idle: 'Ready',
      listening: 'Listening...',
      transcribing: 'Transcribing...',
      thinking: 'Thinking...',
      speaking: 'Speaking...',
      error: 'Error occurred',
      completed: 'Completed',
    }
    ctx.logger.info(`[Voice] ${labels[newStatus] ?? newStatus}`)
    listeners.forEach(l => l(newStatus))
  }

  async function captureAudio() {
    const mic = ctx.voice?.mic
    if (!mic?.activeId) {
      ctx.logger.warn('[Voice] No active microphone provider')
      return null
    }
    try {
      return await mic.captureOnce()
    } catch (err) {
      ctx.logger.error(`[Voice] Microphone capture failed: ${err.message}`)
      return null
    }
  }

  async function transcribe(input) {
    const asr = ctx.voice?.asr
    if (!asr?.activeId) {
      ctx.logger.warn('[Voice] No active ASR provider')
      return null
    }
    try {
      const result = await asr.transcribe(input)
      return result.text || null
    } catch (err) {
      ctx.logger.error(`[Voice] ASR failed: ${err.message}`)
      return null
    }
  }

  async function queryAgent(text) {
    const agentId = ctx.voice?.activeAgentId
    if (!agentId) {
      ctx.logger.warn('[Voice] No active agent')
      return null
    }

    const agent = ctx.agents?.get(agentId)
    if (!agent) {
      ctx.logger.warn('[Voice] Agent not found')
      return null
    }

    return new Promise((resolve) => {
      let responseText = ''
      const timeout = setTimeout(() => {
        ctx.logger.warn('[Voice] Agent response timeout')
        resolve(responseText || null)
      }, 10000)

      const handle = ctx.on('voice/output/final', (payload) => {
        responseText = payload.text
        clearTimeout(timeout)
        resolve(responseText)
      })

      // 发送消息给 agent
      const message = {
        content: [{ type: 'text', text }],
        source: { kind: 'user', plugin: 'dsh-voice-runtime' },
      }
      agent.followup(message)
    })
  }

  async function speak(text) {
    const tts = ctx.voice?.tts
    const speaker = ctx.voice?.speaker

    if (!tts?.activeId) {
      ctx.logger.warn('[Voice] No active TTS provider')
      return
    }

    if (!speaker?.activeId) {
      ctx.logger.warn('[Voice] No active speaker provider')
      return
    }

    try {
      const audio = await tts.synthesize(text)
      await speaker.play(audio)
    } catch (err) {
      ctx.logger.error(`[Voice] TTS/Speaker failed: ${err.message}`)
    }
  }

  return {
    get status() { return status },

    onStatusChange(callback) {
      listeners.push(callback)
      return () => {
        const idx = listeners.indexOf(callback)
        if (idx >= 0) listeners.splice(idx, 1)
      }
    },

    async run(options = {}) {
      startTime = Date.now()
      setStatus('listening')

      try {
        const audioInput = await captureAudio()
        if (!audioInput) {
          return finish('error', 'No audio captured')
        }

        setStatus('transcribing')
        const inputText = await transcribe(audioInput)
        if (!inputText) {
          return finish('error', 'Transcription failed')
        }

        ctx.logger.info(`[Voice] User said: "${inputText}"`)

        setStatus('thinking')
        const outputText = await queryAgent(inputText)

        if (outputText) {
          setStatus('speaking')
          await speak(outputText)
        }

        return finish('completed')
      } catch (err) {
        ctx.logger.error(`[Voice] Session error: ${err.message}`)
        return finish('error', err.message)
      }

      function finish(finalStatus, error) {
        setStatus(finalStatus)
        return {
          status: finalStatus,
          durationMs: Date.now() - startTime,
          error,
        }
      }
    },
  }
}
