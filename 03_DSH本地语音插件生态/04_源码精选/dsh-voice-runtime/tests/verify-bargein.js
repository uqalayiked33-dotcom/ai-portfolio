// ── Barge-in 验证脚本 ─────────────────────────────────────────────
// 测试实时打断机制：用户打断 AI 播放。
// ──────────────────────────────────────────────────────────────────

import { Context } from '~/.dsh/profiles/node_modules/@deepseek-ai/cordis/lib/index.js'
import { apply } from '~/.dsh/profiles/web/node_modules/dsh-voice-runtime/voice.js'
import { MockASRProvider } from '~/.dsh/profiles/web/node_modules/dsh-voice-runtime/providers/asr/mock.js'
import { MockTTSProvider } from '~/.dsh/profiles/web/node_modules/dsh-voice-runtime/providers/tts/mock.js'
import { MockMicrophoneProvider } from '~/.dsh/profiles/web/node_modules/dsh-voice-runtime/providers/microphone/mock.js'
import { MockSpeakerProvider } from '~/.dsh/profiles/web/node_modules/dsh-voice-runtime/providers/speaker/mock.js'

let failures = 0
function check(label, ok, detail = '') {
  const mark = ok ? 'PASS' : 'FAIL'
  if (!ok) failures += 1
  console.log(`  [${mark}] ${label}${detail ? ` — ${detail}` : ''}`)
}

console.log('=== Barge-in 验证 (dsh-voice-runtime) ===\n')

// ── 0. 搭建环境 ──────────────────────────────────────────────────
const ctx = new Context()
ctx.agents = {
  roots: () => [{ id: 'bargein-test-agent', followup: () => {} }],
  get: (id) => {
    if (id === 'bargein-test-agent') return { id: 'bargein-test-agent', followup: () => {} }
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
ctx.voice.bindVoiceAgent('bargein-test-agent')

const orch = ctx.voice.orchestrator

// ── 1. API 存在性 ──────────────────────────────────────────────────
console.log('A. Barge-in API')
check('orch.interruptCount 属性存在', typeof orch.interruptCount === 'number')
check('orch.resetInterruptCount 是函数', typeof orch.resetInterruptCount === 'function')
check('初始 interruptCount=0', orch.interruptCount === 0)

// ── 2. AI 播放中断 ────────────────────────────────────────────────
console.log('\nB. AI 播放中断')
// 模拟进入 SPEAKING 状态
orch.start()
ctx.emit('voice/audio', { input: { mimeType: 'audio/wav', data: new ArrayBuffer(200) } })
orch.stop()
await new Promise((r) => setTimeout(r, 100))

// 触发 voice/output/final 进入 SPEAKING
ctx.emit('voice/output/final', { text: 'AI 正在回复...' })
await new Promise((r) => setTimeout(r, 50))
check('进入 SPEAKING 状态', orch.status === 'speaking')

// 打断
orch.interrupt('user-spoke')
await new Promise((r) => setTimeout(r, 50))
check('interrupt 后状态为 interrupted', orch.status === 'interrupted')
check('interruptCount=1', orch.interruptCount === 1)

// ── 3. TTS 停止 ───────────────────────────────────────────────────
console.log('\nC. TTS 停止')
orch.resetInterruptCount()
orch.onPlaybackFinished()

// 模拟 TTS 合成过程中被打断
const ttsEvents = []
ctx.on('voice/tts/result', (r) => ttsEvents.push(r))

orch.start()
ctx.emit('voice/audio', { input: { mimeType: 'audio/wav', data: new ArrayBuffer(300) } })
orch.stop()
await new Promise((r) => setTimeout(r, 100))

// 触发 TTS 合成
ctx.emit('voice/output/final', { text: '长文本回复...' })
await new Promise((r) => setTimeout(r, 30))

// 立即打断
orch.interrupt('urgent')
await new Promise((r) => setTimeout(r, 50))
check('TTS 合成过程中打断成功', orch.status === 'interrupted')
check('interruptCount=1', orch.interruptCount === 1)

orch.onPlaybackFinished()

// ── 4. ASR 取消 ───────────────────────────────────────────────────
console.log('\nD. ASR 取消')
// 测试 streaming ASR 取消
ctx.voice.asr.setActive('mock-asr')
orch.setStreamingMode(true)
orch.resetInterruptCount()

orch.start()
ctx.emit('voice/audio', { input: { mimeType: 'audio/wav', data: new ArrayBuffer(400) } })
await new Promise((r) => setTimeout(r, 50))

// 打断
orch.interrupt('asr-cancel')
await new Promise((r) => setTimeout(r, 50))
check('streaming ASR 打断成功', orch.status === 'interrupted')
check('interruptCount=1', orch.interruptCount === 1)

orch.setStreamingMode(false)
orch.onPlaybackFinished()
await new Promise((r) => setTimeout(r, 50))

// ── 5. 状态恢复 ───────────────────────────────────────────────────
console.log('\nE. 状态恢复')
orch.resetInterruptCount()
check('resetInterruptCount 后 interruptCount=0', orch.interruptCount === 0)

// 从 IDLE 恢复到 IDLE
orch.start()
await new Promise((r) => setTimeout(r, 10))
console.log(`[DEBUG] after start: orch.status=${orch.status}, state=${ctx.voice.state.current}`)
check('IDLE → start → listening', orch.status === 'listening')
check('voice/state 为 LISTENING', ctx.voice.state.current === 'LISTENING')

// 发送音频数据
ctx.emit('voice/audio', { input: { mimeType: 'audio/wav', data: new ArrayBuffer(100) } })
await new Promise((r) => setTimeout(r, 10))

orch.stop()
await new Promise((r) => setTimeout(r, 100))
console.log(`[DEBUG] after stop: orch.status=${orch.status}, state=${ctx.voice.state.current}`)
check('listening → stop → processing', orch.status === 'processing')
check('voice/state 为 PROCESSING', ctx.voice.state.current === 'PROCESSING')

orch.onPlaybackFinished()
check('processing → onPlaybackFinished → idle', orch.status === 'idle')
check('voice/state 为 IDLE', ctx.voice.state.current === 'IDLE')

// ── 6. 重复 interrupt ──────────────────────────────────────────────
console.log('\nF. 重复 interrupt 安全')
orch.resetInterruptCount()

orch.start()
ctx.emit('voice/audio', { input: { mimeType: 'audio/wav', data: new ArrayBuffer(500) } })
orch.stop()
await new Promise((r) => setTimeout(r, 100))
ctx.emit('voice/output/final', { text: '回复...' })
await new Promise((r) => setTimeout(r, 50))

// 多次打断
orch.interrupt('first')
orch.interrupt('second')
orch.interrupt('third')
await new Promise((r) => setTimeout(r, 50))

check('多次 interrupt 后状态为 interrupted', orch.status === 'interrupted')
check('interruptCount=3', orch.interruptCount === 3)

orch.onPlaybackFinished()

// ── 7. 不破坏现有 API ──────────────────────────────────────────────
console.log('\nG. 现有 API 兼容性')
check('voice.state.current 存在', typeof ctx.voice.state.current === 'string')
check('voice.asr.transcribe 存在', typeof ctx.voice.asr.transcribe === 'function')
check('voice.tts.synthesize 存在', typeof ctx.voice.tts.synthesize === 'function')
check('voice.vad.detect 存在', typeof ctx.voice.vad.detect === 'function')
check('orch.start 存在', typeof orch.start === 'function')
check('orch.stop 存在', typeof orch.stop === 'function')
check('orch.interrupt 存在', typeof orch.interrupt === 'function')
check('orch.streamingMode 属性存在', typeof orch.streamingMode === 'boolean')

console.log(`\n=== 结果: ${failures === 0 ? '全部通过' : failures + ' 项失败'} ===`)
process.exit(failures === 0 ? 0 : 1)
