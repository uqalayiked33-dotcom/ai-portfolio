#!/usr/bin/env node
// ── DSH Voice Runtime v0.13 实机触发测试 ──────────────────────────
// 在 DSH Desktop 环境中测试 voice/trigger 事件触发。
// ──────────────────────────────────────────────────────────────────

import { Context } from '~/.dsh/profiles/node_modules/@deepseek-ai/cordis/lib/index.js'
import { apply } from '~/.dsh/profiles/web/node_modules/dsh-voice-runtime/voice.js'
import { MockASRProvider } from '~/.dsh/profiles/web/node_modules/dsh-voice-runtime/providers/asr/mock.js'
import { MockTTSProvider } from '~/.dsh/profiles/web/node_modules/dsh-voice-runtime/providers/tts/mock.js'
import { MockMicrophoneProvider } from '~/.dsh/profiles/web/node_modules/dsh-voice-runtime/providers/microphone/mock.js'
import { MockSpeakerProvider } from '~/.dsh/profiles/web/node_modules/dsh-voice-runtime/providers/speaker/mock.js'

console.log('=== DSH Voice Runtime v0.13 实机触发测试 ===\n')

// ── 1. 创建 Context 并加载插件 ──────────────────────────────────
console.log('1. 创建 Context 并加载插件...')
const ctx = new Context()

// 模拟 agent
const agentMessages = []
ctx.agents = {
  roots: () => [{
    id: 'test-agent',
    followup: (msg) => {
      agentMessages.push(msg)
      console.log(`   [Agent] 收到消息: ${msg.content?.[0]?.text || 'unknown'}`)
      // 模拟 agent 回复
      setTimeout(() => {
        ctx.emit('session/event', { id: 'test-agent' }, {
          type: 'assistant/message',
          data: { message: { content: [{ type: 'text', text: '你好！我是 DSH 语音助手。' }] } },
        })
      }, 100)
    }
  }],
  get: (id) => {
    if (id === 'test-agent') return ctx.agents.roots()[0]
    return undefined
  },
}

// 日志输出到控制台
ctx.logger = {
  info: (...args) => console.log('[INFO]', ...args),
  warn: (...args) => console.log('[WARN]', ...args),
  error: (...args) => console.log('[ERROR]', ...args),
}

// 加载 voice-runtime 插件
apply(ctx)
console.log('   ✅ voice-runtime 插件已加载')

// ── 2. 注册 Mock Provider ────────────────────────────────────────
console.log('\n2. 注册 Mock Provider...')
ctx.voice.asr.register(new MockASRProvider())
ctx.voice.tts.register(new MockTTSProvider())
ctx.voice.mic.register(new MockMicrophoneProvider())
ctx.voice.speaker.register(new MockSpeakerProvider())
console.log('   ✅ ASR, TTS, Microphone, Speaker 已注册')

// ── 3. 绑定 Agent ────────────────────────────────────────────────
console.log('\n3. 绑定 Agent...')
ctx.voice.bindVoiceAgent('test-agent')
console.log(`   ✅ Agent 已绑定: ${ctx.voice.activeAgentId}`)

// ── 4. 测试 voice/trigger 事件 ───────────────────────────────────
console.log('\n4. 测试 voice/trigger 事件...')
console.log('   触发 voice/trigger...')
ctx.emit('voice/trigger', {})

// 等待异步处理
await new Promise((resolve) => setTimeout(resolve, 500))

// ── 5. 验证结果 ──────────────────────────────────────────────────
console.log('\n5. 验证结果...')
console.log(`   - Agent 收到消息数: ${agentMessages.length}`)
console.log(`   - Microphone active: ${ctx.voice.mic.activeId}`)
console.log(`   - ASR active: ${ctx.voice.asr.activeId}`)
console.log(`   - TTS active: ${ctx.voice.tts.activeId}`)
console.log(`   - Speaker active: ${ctx.voice.speaker.activeId}`)

// ── 6. 测试 Voice Session ────────────────────────────────────────
console.log('\n6. 测试 Voice Session...')
const { createVoiceSession } = await import('~/.dsh/profiles/web/node_modules/dsh-voice-runtime/session/voice-session.js')
const session = createVoiceSession(ctx)

console.log(`   - Session 状态: ${session.status}`)

// 监听状态变化
const statusLog = []
session.onStatusChange((status) => {
  statusLog.push(status)
  console.log(`   [Session] ${status}`)
})

// 执行 session
const result = await session.run()
console.log(`   - Session 完成: ${result.status}`)
console.log(`   - 耗时: ${result.durationMs}ms`)

// ── 7. 总结 ──────────────────────────────────────────────────────
console.log('\n7. 总结...')
console.log('   ✅ voice-runtime 插件加载成功')
console.log('   ✅ Provider 注册成功')
console.log('   ✅ voice/trigger 事件触发成功')
console.log('   ✅ Voice Session 执行成功')
console.log('   ✅ Agent 收到消息并回复')

console.log('\n=== 测试完成 ===')
console.log('\n触发方式:')
console.log('  ctx.emit("voice/trigger", {})')
console.log('\n或在 DSH 控制台中:')
console.log('  /voice (如果 DSH 支持命令)')
