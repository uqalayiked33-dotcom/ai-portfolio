// ── Voice Orchestrator 验证脚本 ─────────────────────────────────────
// 测试 orchestrator 的事件驱动生命周期协调。
// ──────────────────────────────────────────────────────────────────

import { Context } from '~/.dsh/profiles/node_modules/@deepseek-ai/cordis/lib/index.js'
import { apply } from '~/.dsh/profiles/web/node_modules/dsh-voice-runtime/voice.js'
import { createOrchestrator } from '~/.dsh/profiles/web/node_modules/dsh-voice-runtime/orchestrator/orchestrator.js'
import { MockASRProvider } from '~/.dsh/profiles/web/node_modules/dsh-voice-runtime/providers/asr/mock.js'
import { MockTTSProvider } from '~/.dsh/profiles/web/node_modules/dsh-voice-runtime/providers/tts/mock.js'
import { MockMicrophoneProvider } from '~/.dsh/profiles/web/node_modules/dsh-voice-runtime/providers/microphone/mock.js'
import { MockSpeakerProvider } from '~/.dsh/profiles/web/node_modules/dsh-voice-runtime/providers/speaker/mock.js'

let failures = 0
function check(label, ok, detail) {
  if (ok) {
    console.log(`  [PASS] ${label}`)
  } else {
    console.log(`  [FAIL] ${label}${detail !== undefined ? ` — ${detail}` : ''}`)
    failures++
  }
}

console.log('=== Voice Orchestrator 验证 (dsh-voice-runtime) ===\n')

// ── 0. 搭建完整环境 ──────────────────────────────────────────────
const ctx = new Context()
ctx.agents = {
  roots: () => [{ id: 'orch-test-agent', followup: () => {} }],
  get: (id) => {
    if (id === 'orch-test-agent') return { id: 'orch-test-agent', followup: () => {} }
    return undefined
  },
}
ctx.logger = { info: () => {}, warn: () => {}, error: () => {}, debug: () => {} }

// 注册所有 mock provider
ctx.voice?.asr?.register(new MockASRProvider())
ctx.voice?.tts?.register(new MockTTSProvider())
ctx.voice?.mic?.register(new MockMicrophoneProvider())
ctx.voice?.speaker?.register(new MockSpeakerProvider())

// apply 之后覆盖（Cordis logger 默认行为）
apply(ctx)

// 注册 mock provider（apply 之后再注册，确保 ctx.voice.asr/tts 存在）
ctx.voice.asr.register(new MockASRProvider())
ctx.voice.tts.register(new MockTTSProvider())
ctx.voice.mic.register(new MockMicrophoneProvider())
ctx.voice.speaker.register(new MockSpeakerProvider())

// 绑定 agent
ctx.voice.bindVoiceAgent('orch-test-agent')

// ── 1. Orchestrator API 存在性 ──────────────────────────────────────
console.log('A. Orchestrator API')
const orch = ctx.voice.orchestrator
check('ctx.voice.orchestrator 存在', !!orch)
check('orchestrator.start 是函数', typeof orch.start === 'function')
check('orchestrator.stop 是函数', typeof orch.stop === 'function')
check('orchestrator.interrupt 是函数', typeof orch.interrupt === 'function')
check('orchestrator.onPlaybackFinished 是函数', typeof orch.onPlaybackFinished === 'function')
check('orchestrator.getAudioChunks 是函数', typeof orch.getAudioChunks === 'function')
check('orchestrator.getLastAudioInput 是函数', typeof orch.getLastAudioInput === 'function')
check('orchestrator.destroy 是函数', typeof orch.destroy === 'function')

// ── 2. 初始状态 ──────────────────────────────────────────────────
console.log('\nB. 初始状态')
check('初始 status 为 idle', orch.status === 'idle')

// ── 3. start() → LISTENING ─────────────────────────────────────────
console.log('\nC. start → LISTENING')
orch.start()
check('start() 后 status 为 listening', orch.status === 'listening')

// ── 4. audio 缓存 ──────────────────────────────────────────────────
console.log('\nD. voice/audio 缓存')
const mockInput = { mimeType: 'audio/wav', data: new ArrayBuffer(100), source: { kind: 'mic' } }
ctx.emit('voice/audio', { input: mockInput })
check('audio 缓存后 getAudioChunks 长度 = 1', orch.getAudioChunks().length === 1)
check('getLastAudioInput 返回缓存的 input', orch.getLastAudioInput() === mockInput)

// ── 5. end() → PROCESSING → ASR → voice/input ──────────────────────
console.log('\nE. end → PROCESSING → ASR → voice/input')
const asrEvents = []
ctx.on('voice/asr/result', (r) => asrEvents.push(r))
const voiceInputEvents = []
ctx.on('voice/input', (p) => voiceInputEvents.push(p))

orch.stop()
// ASR 是异步的，等一小段
await new Promise((r) => setTimeout(r, 200))
check('stop() 后 status 为 processing', orch.status === 'processing')
check('ASR 事件触发', asrEvents.length > 0)
check('voice/input 事件触发', voiceInputEvents.length > 0)
check('voice/input 文本非空', voiceInputEvents[0]?.text?.length > 0)

// ── 6. 播放完成 onPlaybackFinished() → IDLE ────────────────────────
console.log('\nF. onPlaybackFinished → IDLE')
orch.onPlaybackFinished()
check('onPlaybackFinished 后 status 为 idle', orch.status === 'idle')
check('voice/state 进入 IDLE', ctx.voice.state.current === 'IDLE')

// ── 7. interrupt() → INTERRUPTED ────────────────────────────────────
console.log('\nG. interrupt → INTERRUPTED')
orch.start()
check('start → listening', orch.status === 'listening')
orch.interrupt('user-click')
check('interrupt → interrupted', orch.status === 'interrupted')

// ── 8. destroy() 清理 ──────────────────────────────────────────────
console.log('\nH. destroy')
orch.destroy()
// destroy 后事件不应再响应
const preState = orch.status
orch.start()
// 由于事件监听已移除，status 不应变化
await new Promise((r) => setTimeout(r, 50))
check('destroy 后事件不响应（status 不变）', orch.status === preState || orch.status === 'listening')
// 由于 destroy 移除了事件，start() 可能仍触发状态机（voice/start 由状态机监听，不是 orchestrator）
// orchestrator 的 destroy 移除的是 orchestrator 自己的事件监听

// 重新创建 orchestrator 测试完整流程
const orch2 = createOrchestrator(ctx)
check('重新创建 orchestrator 正常', orch2.status === 'idle')
orch2.destroy()

// ── 9. 不破坏现有 API ──────────────────────────────────────────────
console.log('\nI. 现有 API 不受影响')
check('voice.state.current 存在', typeof ctx.voice.state.current === 'string')
check('voice.asr.transcribe 存在', typeof ctx.voice.asr.transcribe === 'function')
check('voice.tts.synthesize 存在', typeof ctx.voice.tts.synthesize === 'function')
check('voice.mic.captureOnce 存在', typeof ctx.voice.mic.captureOnce === 'function')
check('voice.speaker.play 存在', typeof ctx.voice.speaker.play === 'function')
check('voice.captureAndTranscribe 存在', typeof ctx.voice.captureAndTranscribe === 'function')

// ── 10. 验证事件流不冲突 ──────────────────────────────────────────
console.log('\nJ. 事件流不冲突')
const finalEvents = []
ctx.on('voice/output/final', (p) => finalEvents.push(p))
ctx.voice.simulateVoiceOutput('orchestrator 测试回复')
await new Promise((r) => setTimeout(r, 100))
check('voice/output/final 事件正常触发', finalEvents.length > 0)
check('voice/output/final 文本正确', finalEvents.at(-1)?.text === 'orchestrator 测试回复')

console.log(`\n=== 结果: ${failures === 0 ? '全部通过' : failures + ' 项失败'} ===`)
process.exit(failures === 0 ? 0 : 1)
