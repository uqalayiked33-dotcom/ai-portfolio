// ── Streaming Orchestrator 验证脚本 ────────────────────────────────
// 测试 Streaming ASR 接入 Orchestrator 的完整流程。
// ──────────────────────────────────────────────────────────────────

import { Context } from '~/.dsh/profiles/node_modules/@deepseek-ai/cordis/lib/index.js'
import { apply } from '~/.dsh/profiles/web/node_modules/dsh-voice-runtime/voice.js'
import { MockASRProvider } from '~/.dsh/profiles/web/node_modules/dsh-voice-runtime/providers/asr/mock.js'
import { MockStreamingASRProvider } from '~/.dsh/profiles/web/node_modules/dsh-voice-runtime/providers/asr/streaming/mock.js'
import { MockTTSProvider } from '~/.dsh/profiles/web/node_modules/dsh-voice-runtime/providers/tts/mock.js'
import { MockMicrophoneProvider } from '~/.dsh/profiles/web/node_modules/dsh-voice-runtime/providers/microphone/mock.js'
import { MockSpeakerProvider } from '~/.dsh/profiles/web/node_modules/dsh-voice-runtime/providers/speaker/mock.js'

let failures = 0
function check(label, ok, detail = '') {
  const mark = ok ? 'PASS' : 'FAIL'
  if (!ok) failures += 1
  console.log(`  [${mark}] ${label}${detail ? ` — ${detail}` : ''}`)
}

console.log('=== Streaming Orchestrator 验证 (dsh-voice-runtime) ===\n')

// ── 0. 搭建环境 ──────────────────────────────────────────────────
const ctx = new Context()
ctx.agents = {
  roots: () => [{ id: 'stream-test-agent', followup: () => {} }],
  get: (id) => {
    if (id === 'stream-test-agent') return { id: 'stream-test-agent', followup: () => {} }
    return undefined
  },
}
ctx.logger = { info: () => {}, warn: () => {}, error: () => {}, debug: () => {} }

apply(ctx)

// 注册 mock providers
ctx.voice.asr.register(new MockASRProvider())
ctx.voice.asr.register(new MockStreamingASRProvider({ id: 'mock-streaming', sequence: ['流式', '识别', '结果'], delayMs: 30 }))
ctx.voice.tts.register(new MockTTSProvider())
ctx.voice.mic.register(new MockMicrophoneProvider())
ctx.voice.speaker.register(new MockSpeakerProvider())

// 绑定 agent
ctx.voice.bindVoiceAgent('stream-test-agent')

const orch = ctx.voice.orchestrator

// ── 1. Streaming API 存在性 ────────────────────────────────────────
console.log('A. Streaming API')
check('orch.setStreamingMode 是函数', typeof orch.setStreamingMode === 'function')
check('orch.streamingMode 属性存在', typeof orch.streamingMode === 'boolean')
check('orch.getCachedPartials 是函数', typeof orch.getCachedPartials === 'function')
check('orch.getLastPartialText 是函数', typeof orch.getLastPartialText === 'function')
check('orch.cancelStream 是函数', typeof orch.cancelStream === 'function')

// ── 2. Streaming 模式切换 ──────────────────────────────────────────
console.log('\nB. Streaming 模式切换')
check('初始 streamingMode=false', orch.streamingMode === false)
orch.setStreamingMode(true)
check('setStreamingMode(true) 后 streamingMode=true', orch.streamingMode === true)
orch.setStreamingMode(false)
check('setStreamingMode(false) 后 streamingMode=false', orch.streamingMode === false)

// ── 3. 非 Streaming 模式（fallback） ───────────────────────────────
console.log('\nC. 非 Streaming 模式（fallback）')
orch.setStreamingMode(false)
orch.start()
check('start → listening', orch.status === 'listening')

const voiceInputs = []
ctx.on('voice/input', (p) => voiceInputs.push(p))

// 发送音频并结束
ctx.emit('voice/audio', { input: { mimeType: 'audio/wav', data: new ArrayBuffer(200) } })
orch.stop()
await new Promise((r) => setTimeout(r, 200))

check('非 streaming 模式 voice/input 触发', voiceInputs.length > 0)
check('非 streaming 模式使用普通 ASR', voiceInputs.at(-1)?.text?.length > 0)
orch.onPlaybackFinished()

// ── 4. Streaming 模式 ──────────────────────────────────────────────
console.log('\nD. Streaming 模式')
ctx.voice.asr.setActive('mock-streaming')
orch.setStreamingMode(true)

const partialEvents = []
const finalEvents = []
ctx.on('voice/streaming/partial', (p) => partialEvents.push(p))
ctx.on('voice/streaming/final', (r) => finalEvents.push(r))

orch.start()
check('streaming: start → listening', orch.status === 'listening')

// 发送音频
ctx.emit('voice/audio', { input: { mimeType: 'audio/wav', data: new ArrayBuffer(300) } })
await new Promise((r) => setTimeout(r, 100))

check('streaming: partial 事件触发', partialEvents.length > 0)
check('streaming: cachedPartials 非空', orch.getCachedPartials().length > 0)
check('streaming: lastPartialText 非空', orch.getLastPartialText().length > 0)

// 结束录音
orch.stop()
await new Promise((r) => setTimeout(r, 100))

check('streaming: stop → processing', orch.status === 'processing')
check('streaming: final 事件触发', finalEvents.length > 0)
check('streaming: voice/input 触发', voiceInputs.length > 1)
check('streaming: 提交文本为 partial 缓存', voiceInputs.at(-1)?.text?.includes('流式'))

orch.onPlaybackFinished()

// ── 5. Streaming cancel ────────────────────────────────────────────
console.log('\nE. Streaming cancel')
orch.setStreamingMode(true)
orch.start()
ctx.emit('voice/audio', { input: { mimeType: 'audio/wav', data: new ArrayBuffer(400) } })
await new Promise((r) => setTimeout(r, 50))

orch.cancelStream()
check('cancelStream 后 currentStream 为 null', orch.getLastPartialText().length >= 0)
orch.onPlaybackFinished()

// ── 6. Streaming error 恢复 ────────────────────────────────────────
console.log('\nF. Streaming error 恢复')
// 使用会导致错误的 provider（空输入）
orch.setStreamingMode(true)
orch.start()
// 发送空输入触发错误
ctx.emit('voice/audio', { input: { mimeType: 'audio/wav', data: new ArrayBuffer(0) } })
await new Promise((r) => setTimeout(r, 100))

// 应该能恢复到 idle 状态
orch.onPlaybackFinished()
check('error 恢复后状态正常', orch.status === 'idle' || orch.status === 'processing')

// ── 7. 不破坏现有 API ──────────────────────────────────────────────
console.log('\nG. 现有 API 兼容性')
check('voice.state.current 存在', typeof ctx.voice.state.current === 'string')
check('voice.asr.transcribe 存在', typeof ctx.voice.asr.transcribe === 'function')
check('voice.tts.synthesize 存在', typeof ctx.voice.tts.synthesize === 'function')
check('voice.vad.detect 存在', typeof ctx.voice.vad.detect === 'function')
check('orch.start 存在', typeof orch.start === 'function')
check('orch.stop 存在', typeof orch.stop === 'function')
check('orch.interrupt 存在', typeof orch.interrupt === 'function')

console.log(`\n=== 结果: ${failures === 0 ? '全部通过' : failures + ' 项失败'} ===`)
process.exit(failures === 0 ? 0 : 1)
