// ── Voice Command ──────────────────────────────────────────────────
// 提供 /voice 命令入口，触发一次完整的语音交互。
// 使用 DSH dsh-commands 服务注册斜杠命令（host 端，供 client 的
// remote.commands.execute 调用），并保留 inputTriggers / session/event
// 作为补充触发通道。
// ──────────────────────────────────────────────────────────────────

import { createVoiceSession } from '../session/voice-session.js'

/**
 * 注册 Voice Command
 * @param {import('@deepseek-ai/cordis').Context} ctx
 */
export function registerVoiceCommand(ctx) {
  // ── 1. 注册 /voice 到 dsh-commands（host 端原生命令）──────────────
  // 这是 client 端 remote.commands.execute(sessionId, '/voice') 的触发通道。
  let hasCommands = false
  try { hasCommands = !!ctx.commands } catch {}
  if (hasCommands && typeof ctx.commands?.register === 'function') {
    try {
      ctx.commands.register({
        name: 'voice',
        description: '启动一次语音交互（录音 → 识别 → 回复）',
        handler: () => {
          ctx.logger.info('[Voice Command] /voice command executed via dsh-commands')
          void runVoiceSession(ctx)
          return { kind: 'success', text: '已启动语音交互' }
        },
      })
      ctx.logger.info('[Voice Command] Registered /voice command via dsh-commands')
    } catch (err) {
      ctx.logger.warn(`[Voice Command] dsh-commands register failed: ${err.message}`)
    }
  }

  // ── 2. inputTriggers（client-side，若可用则注册 /voice 命令候选）──
  let hasInputTriggers = false
  try { hasInputTriggers = !!ctx.inputTriggers } catch {}
  if (hasInputTriggers) {
    const unregister = ctx.inputTriggers.registerSource({
      trigger: '/',
      name: 'voice',
      order: 100,
      candidates: (session, req) => {
        return [{
          name: 'voice',
          label: '启动语音交互',
          description: '触发一次完整的语音问答循环',
        }]
      },
      onPick: (pick) => {
        ctx.logger.info('[Voice Command] /voice command picked')
        ctx.emit('voice/trigger', {})
        return { text: '' }
      },
      matchSpace: (session, token) => false,
      matchEnter: (session, line, signal, envelope) => {
        ctx.logger.info('[Voice Command] /voice command confirmed via Enter')
        ctx.emit('voice/trigger', {})
        return true
      },
      lexicon: (session) => ['voice'],
    }, 'voice-command')

    ctx.logger.info('[Voice Command] Registered /voice slash command via inputTriggers')
  } else {
    // Fallback: 监听 session/event 命令事件
    ctx.on('session/event', (session, event) => {
      if (event.type !== 'command') return

      const command = event.data?.command
      if (command !== '/voice') return

      ctx.logger.info(`[Voice Command] Received /voice command in session ${session.id}`)
      ctx.emit('voice/trigger', {})
    })

    ctx.logger.info('[Voice Command] Registered /voice command via session/event fallback')
  }

  // ── 3. 监听 voice/trigger 事件 ────────────────────────────────────
  ctx.on('voice/trigger', (payload) => {
    ctx.logger.info('[Voice Command] voice/trigger received')
    void runVoiceSession(ctx)
  })

  ctx.logger.info('[Voice Command] Registered /voice command and voice/trigger event')
}

// 启动一次完整 voice session（统一入口）
function runVoiceSession(ctx) {
  const voiceSession = createVoiceSession(ctx)
  return voiceSession.run().then((result) => {
    ctx.logger.info(`[Voice Command] Session ${result.status} (${result.durationMs}ms)`)
  }).catch((err) => {
    ctx.logger.error(`[Voice Command] Session failed: ${err.message}`)
  })
}
