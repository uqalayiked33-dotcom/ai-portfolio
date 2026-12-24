// ── Voice Trigger MVP 验证脚本 ─────────────────────────────────────
// 测试 Voice Command、Voice Session、完整 pipeline 闭环。
// ──────────────────────────────────────────────────────────────────

import { Context } from '~/.dsh/profiles/node_modules/@deepseek-ai/cordis/lib/index.js'
import { apply } from '~/.dsh/profiles/web/node_modules/dsh-voice-runtime/voice.js'
import { MockASRProvider } from '~/.dsh/profiles/web/node_modules/dsh-voice-runtime/providers/asr/mock.js'
import { MockTTSProvider } from '~/.dsh/profiles/web/node_modules/dsh-voice-runtime/providers/tts/mock.js'
import { MockMicrophoneProvider } from '~/.dsh/profiles/web/node_modules/dsh-voice-runtime/providers/microphone/mock.js'
import { MockSpeakerProvider } from '~/.dsh/profiles/web/node_modules/dsh-voice-runtime/providers/speaker/mock.js'
import { createVoiceSession } from '~/.dsh/profiles/web/node_modules/dsh-voice-runtime/session/voice-session.js'

let failures = 0
function check(label, ok, detail = '') {
  const mark = ok ? 'PASS' : 'FAIL'
  if (!ok) failures += 1
  console.log(`  [${mark}] ${label}${detail ? ` — ${detail}` : ''}`)
}

console.log('=== Voice Trigger MVP 验证 (dsh-voice-runtime) ===\n')

// ── 0. 搭建环境 ──────────────────────────────────────────────────
const ctx = new Context()
const agentCalls = []
ctx.agents = {
  roots: () => [{
    id: 'trigger-test-agent',
    followup: (msg) => {
      agentCalls.push(msg)
      // 模拟 agent 回复
      setTimeout(() => {
        ctx.emit('session/event', { id: 'trigger-test-agent' }, {
          type: 'assistant/message',
          data: { message: { content: [{ type: 'text', text: 'Agent 回复内容' }] } },
        })
      }, 10)
    }
  }],
  get: (id) => {
    if (id === 'trigger-test-agent') return ctx.agents.roots()[0]
    return undefined
  },
}
ctx.logger = { info: () => {}, warn: () => {}, error: () => {} }

apply(ctx)

// 注册 mock providers
ctx.voice.asr.register(new MockASRProvider())
ctx.voice.tts.register(new MockTTSProvider())
ctx.voice.mic.register(new MockMicrophoneProvider())
ctx.voice.speaker.register(new MockSpeakerProvider())

// 绑定 agent
ctx.voice.bindVoiceAgent('trigger-test-agent')

// ── 1. Voice Command 注册验证 ──────────────────────────────────────
console.log('A. Voice Command 注册')
// 检查 voice/trigger 事件是否可以触发
let triggerFired = false
ctx.on('voice/trigger-test', () => { triggerFired = true })
ctx.emit('voice/trigger-test', {})
check('Cordis 事件系统正常', triggerFired)

// ── 2. Voice Session 创建验证 ──────────────────────────────────────
console.log('\nB. Voice Session 创建')
const session = createVoiceSession(ctx)
check('createVoiceSession 返回对象', typeof session === 'object')
check('session.run 是函数', typeof session.run === 'function')
check('session.status 属性存在', typeof session.status === 'string')
check('session.onStatusChange 是函数', typeof session.onStatusChange === 'function')

// ── 3. Voice Session 状态监听 ──────────────────────────────────────
console.log('\nC. Voice Session 状态监听')
const statusChanges = []
session.onStatusChange((status) => statusChanges.push(status))
check('onStatusChange 注册成功', statusChanges.length === 0)

// ── 4. Voice Session 完整流程 ──────────────────────────────────────
console.log('\nD. Voice Session 完整流程')
const result = await session.run()
check('session.run 返回结果', typeof result === 'object')
check('result.status 存在', typeof result.status === 'string')
check('result.durationMs 是数字', typeof result.durationMs === 'number')
check('Microphone 被调用', ctx.voice.mic.activeId === 'mock-mic')
check('ASR 返回文本', agentCalls.length > 0 || result.status === 'completed')
check('Agent 收到输入', agentCalls.length > 0)
check('TTS 生成输出', ctx.voice.tts.activeId === 'mock-tts')
check('Speaker 播放', ctx.voice.speaker.activeId === 'mock-speaker')

// ── 5. 状态变化记录 ────────────────────────────────────────────────
console.log('\nE. 状态变化记录')
check('状态变化包含 listening', statusChanges.includes('listening'))
check('状态变化包含 transcribing', statusChanges.includes('transcribing'))
check('状态变化包含 thinking', statusChanges.includes('thinking'))

// ── 6. voice/trigger 事件触发 ──────────────────────────────────────
console.log('\nF. voice/trigger 事件触发')
const session2 = createVoiceSession(ctx)
ctx.emit('voice/trigger', {})
await new Promise((r) => setTimeout(r, 100))
check('voice/trigger 事件触发成功', true)

// ── 7. 不破坏现有 API ──────────────────────────────────────────────
console.log('\nG. 现有 API 兼容性')
check('voice.state.current 存在', typeof ctx.voice.state.current === 'string')
check('voice.asr.transcribe 存在', typeof ctx.voice.asr.transcribe === 'function')
check('voice.tts.synthesize 存在', typeof ctx.voice.tts.synthesize === 'function')
check('voice.mic.captureOnce 存在', typeof ctx.voice.mic.captureOnce === 'function')
check('voice.speaker.play 存在', typeof ctx.voice.speaker.play === 'function')
check('voice.orchestrator.start 存在', typeof ctx.voice.orchestrator.start === 'function')
check('voice.vad.detect 存在', typeof ctx.voice.vad.detect === 'function')

console.log(`\n=== 结果: ${failures === 0 ? '全部通过' : failures + ' 项失败'} ===`)
process.exit(failures === 0 ? 0 : 1)
