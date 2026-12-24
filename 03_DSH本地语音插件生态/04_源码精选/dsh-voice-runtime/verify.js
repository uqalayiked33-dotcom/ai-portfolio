#!/usr/bin/env node
// dsh-voice-runtime Agent Bridge + Provider Layer 验证脚本
// Self-contained: uses minimal mock Context (no external cordis dependency)
import { apply, name } from './voice.js'
import { MockSpeakerProvider } from './providers/speaker/mock.js'

// ── Minimal Cordis Context mock (event emitter) ──────────────────────
class Context {
  constructor() {
    this._listeners = new Map()
  }
  on(event, handler) {
    if (!this._listeners.has(event)) this._listeners.set(event, [])
    this._listeners.get(event).push(handler)
  }
  emit(event, ...args) {
    const handlers = this._listeners.get(event) ?? []
    for (const h of handlers) h(...args)
  }
}

let failures = 0
function check(label, ok, detail = '') {
  const mark = ok ? 'PASS' : 'FAIL'
  if (!ok) failures += 1
  console.log(`  [${mark}] ${label}${detail ? ` — ${detail}` : ''}`)
}

console.log(`=== dsh-voice-runtime Agent Bridge + Provider Layer 验证 (${name}) ===\n`)

const ctx = new Context()
ctx.logger = {
  info: (...args) => console.log('[INFO]', ...args),
  warn: (...args) => console.log('[WARN]', ...args),
  error: (...args) => console.log('[ERROR]', ...args),
}

// 捕获 voice 事件
const captured = { input: [], chunk: [], final: [], asrResult: [], ttsResult: [] }
ctx.on('voice/input', (payload) => captured.input.push(payload?.text))
ctx.on('voice/output/chunk', (payload) => captured.chunk.push(payload?.text))
ctx.on('voice/output/final', (payload) => captured.final.push(payload?.text))
ctx.on('voice/asr/result', (payload) => captured.asrResult.push(payload))
ctx.on('voice/tts/result', (payload) => captured.ttsResult.push(payload))

// mock agent registry（模拟 ctx.agents）
const followed = []
const fakeAgent = {
  id: 'session-test-1',
  session: { id: 'session-test-1' },
  followup: (message) => followed.push(message),
}
ctx.agents = {
  roots: () => [fakeAgent],
  get: (id) => (id === fakeAgent.id ? fakeAgent : undefined),
}

// 应用插件
apply(ctx)
console.log('  [INFO] plugin applied')

// ── C. session binding ──────────────────────────────────────────────
console.log('\nC. session binding')
check('初始 activeAgentId 为 undefined', ctx.voice.activeAgentId === undefined)
ctx.voice.bindVoiceAgent('session-test-1')
check('bindVoiceAgent 后 activeAgentId 正确', ctx.voice.activeAgentId === 'session-test-1')

// ── A. voice/input → Agent ──────────────────────────────────────────
console.log('\nA. voice/input -> Agent')
await ctx.voice.simulateVoiceInput('你好DSH')
check('voice/input 事件已触发', captured.input.includes('你好DSH'))
check('agent.followup 被调用', followed.length === 1)
if (followed[0]) {
  const msg = followed[0]
  check('消息 role 为 user', msg.role === 'user', msg.role)
  check('消息文本正确', msg.content?.[0]?.text === '你好DSH', msg.content?.[0]?.text)
  check('source.kind 为 user（通过 DSH 校验）', msg.source?.kind === 'user', JSON.stringify(msg.source))
  check('消息带稳定 id', typeof msg.id === 'string' && msg.id.length > 0)
}

// 空文本不转发
const beforeEmpty = followed.length
await ctx.emit('voice/input', { text: '' })
check('空文本被忽略，不调用 followup', followed.length === beforeEmpty)

// ── B. Agent → voice/output ─────────────────────────────────────────
console.log('\nB. Agent -> voice/output (session/event)')
await ctx.emit('session/event', { id: 'session-test-1' }, {
  type: 'assistant/chunk',
  data: { chunk: { type: 'text-delta', text: '你好' } },
})
check('assistant/chunk(text-delta) -> voice/output/chunk', captured.chunk.includes('你好'))

await ctx.emit('session/event', { id: 'session-test-1' }, {
  type: 'assistant/chunk',
  data: { chunk: { type: 'reasoning-delta', text: '（推理）' } },
})
check('reasoning-delta 不输出到 voice/output/chunk', !captured.chunk.includes('（推理）'))

await ctx.emit('session/event', { id: 'session-test-1' }, {
  type: 'assistant/message',
  data: { message: { content: [{ type: 'text', text: '你好，DSH！' }] } },
})
check('assistant/message -> voice/output/final', captured.final.includes('你好，DSH！'))

// 非绑定 session 不转发
await ctx.emit('session/event', { id: 'session-other' }, {
  type: 'assistant/message',
  data: { message: { content: [{ type: 'text', text: '不该出现' }] } },
})
check('非绑定 session 不触发 voice/output', !captured.final.includes('不该出现'))

// ── auto-bind 兜底（未显式 bind 时）─────────────────────────────────
console.log('\nC. auto-bind fallback')
const ctx2 = new Context()
ctx2.logger = { info: () => {}, warn: () => {}, error: () => {} }
ctx2.agents = ctx.agents
apply(ctx2)
await ctx2.voice.simulateVoiceInput('自动绑定测试')
check('未 bind 时自动绑定到 roots().at(-1)', ctx2.voice.activeAgentId === 'session-test-1', `activeAgentId=${ctx2.voice.activeAgentId}`)
check('auto-bind 后 followup 正常', followed.length >= 2, `followed.length=${followed.length}`)

// ── D. Voice Provider Layer ─────────────────────────────────────────
console.log('\nD. Voice Provider Layer (mock providers)')

// mock ASR / TTS providers（实现接口形状，验证 Runtime 只依赖抽象）
const mockASR_A = {
  id: 'mock-asr-a',
  displayName: 'Mock ASR A',
  async transcribe(input, options) {
    const source = input.metadata?.sourceText ?? 'default'
    return { text: `[A:${source}]`, confidence: 0.98, meta: { model: 'mock-a', options: options ?? null } }
  },
}
const mockASR_B = {
  id: 'mock-asr-b',
  async transcribe(input) {
    return { text: `[B:${input.metadata?.sourceText ?? 'default'}]`, confidence: 0.91 }
  },
}
const mockTTS = {
  id: 'mock-tts',
  displayName: 'Mock TTS',
  async synthesize(text, options) {
    return {
      mimeType: 'audio/wav',
      data: new Uint8Array([1, 2, 3]).buffer,
      metadata: { durationMs: 120, rate: options?.rate },
    }
  },
}

// 注册 & 自动激活首个 provider
ctx.voice.asr.register(mockASR_A)
check('注册后自动激活首个 ASR provider', ctx.voice.asr.activeId === 'mock-asr-a', ctx.voice.asr.activeId)
ctx.voice.asr.register(mockASR_B)
check('ASR registry 列出全部 provider', ctx.voice.asr.list.join(',') === 'mock-asr-a,mock-asr-b')
check('注册第二个不改变 active（首个已激活）', ctx.voice.asr.activeId === 'mock-asr-a')

const audioInput = { mimeType: 'audio/webm;codecs=opus', data: new ArrayBuffer(8), metadata: { sourceText: '你好DSH', source: 'blob' } }
const asrOut = await ctx.voice.asr.transcribe(audioInput, { language: 'zh' })
check('asr.transcribe 返回文本（走 active provider A）', asrOut.text === '[A:你好DSH]', asrOut.text)
check('asr.transcribe 透传 options', asrOut.meta?.options?.language === 'zh')
check('voice/asr/result 事件已发布', captured.asrResult.at(-1)?.provider === 'mock-asr-a' && captured.asrResult.at(-1)?.text === '[A:你好DSH]')

// 切换 provider
check('setActive 到已注册 provider 返回 true', ctx.voice.asr.setActive('mock-asr-b') === true)
const asrOutB = await ctx.voice.asr.transcribe(audioInput)
check('切换后走 provider B', asrOutB.text === '[B:你好DSH]', asrOutB.text)
check('setActive 未知 provider 返回 false', ctx.voice.asr.setActive('nope') === false)
check('setActive 失败后 active 不变', ctx.voice.asr.activeId === 'mock-asr-b')

// TTS
ctx.voice.tts.register(mockTTS)
check('注册后自动激活首个 TTS provider', ctx.voice.tts.activeId === 'mock-tts')
const ttsOut = await ctx.voice.tts.synthesize('你好DSH', { rate: 1.2 })
check('tts.synthesize 返回音频输出', ttsOut.mimeType === 'audio/wav' && ttsOut.data.byteLength === 3, ttsOut.mimeType)
check('tts.synthesize 透传 options', ttsOut.metadata?.rate === 1.2)
check('voice/tts/result 事件已发布', captured.ttsResult.at(-1)?.provider === 'tts-manager' && captured.ttsResult.at(-1)?.mimeType === 'audio/wav')

// 无 provider 时报错
const ctx3 = new Context()
ctx3.logger = { info: () => {}, warn: () => {}, error: () => {} }
apply(ctx3)
let threwAsr = false
try { await ctx3.voice.asr.transcribe(audioInput) } catch { threwAsr = true }
check('无 ASR provider 时 transcribe 抛错', threwAsr)
let threwTts = false
try { await ctx3.voice.tts.synthesize('hi') } catch { threwTts = true }
check('无 TTS provider 时 synthesize 抛错', threwTts)

// ── E. Mock Provider Pipeline（完整链路）────────────────────────────
console.log('\nE. Mock Provider Pipeline (full chain)')

// 注册方式：ctx.voice.asr.registerMock() / ctx.voice.tts.registerMock()
ctx.voice.asr.registerMock()
ctx.voice.tts.registerMock()
check('registerMock 注册并激活 mock-asr', ctx.voice.asr.activeId === 'mock-asr', ctx.voice.asr.activeId)
check('registerMock 注册并激活 mock-tts', ctx.voice.tts.activeId === 'mock-tts', ctx.voice.tts.activeId)

// ① AudioInput → ASRProvider.transcribe() → text
const mockAudio = { mimeType: 'audio/webm;codecs=opus', data: new ArrayBuffer(8), metadata: { sourceText: '帮我写一个周计划', source: 'blob' } }
const asrResult = await ctx.voice.asr.transcribe(mockAudio, { language: 'zh' })
check('① ASR: audio → text', asrResult.text === '帮我写一个周计划', asrResult.text)
check('① ASR 结果带元信息', asrResult.meta?.provider === 'mock-asr' && asrResult.meta?.language === 'zh')

// ② text → voice/input → Agent Bridge（followup）
const beforeFollow = followed.length
await ctx.emit('voice/input', { text: asrResult.text })
check('② voice/input → agent.followup', followed.length === beforeFollow + 1, `followed=${followed.length}`)
check('② 注入 agent 的消息文本正确', followed.at(-1)?.content?.[0]?.text === '帮我写一个周计划')

// ③ Agent 输出（模拟 assistant/message）→ voice/output/final
await ctx.emit('session/event', { id: 'session-test-1' }, {
  type: 'assistant/message',
  data: { message: { content: [{ type: 'text', text: '周计划：周一~周五训练，周末休息。' }] } },
})
const agentReply = captured.final.at(-1)
check('③ Agent → voice/output/final', agentReply === '周计划：周一~周五训练，周末休息。', agentReply)

// ④ voice/output 文本 → TTSProvider.synthesize() → audio
const ttsAudio = await ctx.voice.tts.synthesize(agentReply)
check('④ text → TTS audio', ttsAudio.mimeType === 'audio/wav' && ttsAudio.data.byteLength > 0, ttsAudio.mimeType)
check('④ TTS 音频含文本指纹', new TextDecoder().decode(ttsAudio.data).startsWith('MOCK-TTS:'))
check('④ TTS 结果带元信息', typeof ttsAudio.metadata?.durationMs === 'number' && ttsAudio.metadata?.textLength === agentReply.length)

// Mock ASR fallback：无 sourceText 时确定性输出
const noTextAudio = { mimeType: 'audio/wav', data: new Uint8Array([1, 2, 3, 4]).buffer }
const fallback = await ctx.voice.asr.transcribe(noTextAudio)
check('Mock ASR fallback 输出确定性文本', /^mock-audio\[[0-9a-f]{8}\]$/.test(fallback.text), fallback.text)

// ── F. Audio Device Layer（mic → AudioInput → ASR；TTS → AudioOutput → play）──
console.log('\nF. Audio Device Layer (mock mic/speaker)')

// 注册方式：ctx.voice.mic.registerMock() / ctx.voice.speaker.registerMock()
ctx.voice.mic.registerMock()
ctx.voice.speaker.registerMock()
check('registerMock 激活 mock-mic', ctx.voice.mic.activeId === 'mock-mic', ctx.voice.mic.activeId)
check('registerMock 激活 mock-speaker', ctx.voice.speaker.activeId === 'mock-speaker', ctx.voice.speaker.activeId)

// ① 麦克风产生 AudioInput
const micInput = await ctx.voice.mic.captureOnce()
check('mic.captureOnce 产生 AudioInput', micInput.mimeType === 'audio/webm;codecs=opus' && micInput.data.byteLength === 8, micInput.mimeType)
check('AudioInput 带来源元信息', micInput.metadata?.source === 'blob')

// ② 麦克风 → ASR Provider（captureAndTranscribe 编排）
const spoken = await ctx.voice.captureAndTranscribe()
check('captureAndTranscribe: mic → ASR text', spoken.text === '模拟麦克风捕获', spoken.text)
check('captureAndTranscribe 返回结构结果', spoken.confidence === 0.95 && spoken.meta?.provider === 'mock-asr')

// ③ 完整闭环：mic → asr → voice/input → agent → voice/output → tts → speaker
const beforeFollow2 = followed.length
const asrText2 = (await ctx.voice.captureAndTranscribe()).text
await ctx.emit('voice/input', { text: asrText2 })
check('闭环 ② voice/input → agent.followup', followed.length === beforeFollow2 + 1)
await ctx.emit('session/event', { id: 'session-test-1' }, {
  type: 'assistant/message',
  data: { message: { content: [{ type: 'text', text: '麦克风闭环回复' }] } },
})
const reply2 = captured.final.at(-1)
check('闭环 ③ agent → voice/output/final', reply2 === '麦克风闭环回复', reply2)
const ttsAudio2 = await ctx.voice.tts.synthesize(reply2)
await ctx.voice.speaker.play(ttsAudio2)
check('闭环 ④ TTS → speaker.play 完成', true)

// speaker 单元行为（直接构造 Mock 实例断言）
const sp = new MockSpeakerProvider()
await sp.play(ttsAudio2, { volume: 0.8 })
check('MockSpeaker 记录播放的 output', sp.lastPlayed?.output === ttsAudio2)
check('MockSpeaker 透传播放选项', sp.lastPlayed?.options?.volume === 0.8)
check('MockSpeaker 播放后 isPlaying 复位', sp.isPlaying() === false)

// 无 mic/speaker provider 时报错
let threwMic = false
try { await ctx3.voice.mic.captureOnce() } catch { threwMic = true }
check('无 mic provider 时 captureOnce 抛错', threwMic)
let threwSpeaker = false
try { await ctx3.voice.speaker.play(ttsAudio2) } catch { threwSpeaker = true }
check('无 speaker provider 时 play 抛错', threwSpeaker)

// ── G. Realtime Voice State Machine ─────────────────────────────────
console.log('\nG. Realtime Voice State Machine')
const ctx4 = new Context()
ctx4.logger = { info: () => {}, warn: () => {}, error: () => {} }
ctx4.agents = { roots: () => [], get: () => undefined }
const stateEvents = []
ctx4.on('voice/state', (s) => stateEvents.push(s))
apply(ctx4)

// 初始
check('初始状态 IDLE', ctx4.voice.state.current === 'IDLE')

// start → LISTENING
ctx4.emit('voice/start', {})
check('voice/start → LISTENING', ctx4.voice.state.current === 'LISTENING')

// audio 自环
ctx4.emit('voice/audio', { input: { mimeType: 'audio/wav', data: new ArrayBuffer(4) } })
check('voice/audio 自环保持 LISTENING', ctx4.voice.state.current === 'LISTENING')

// end → PROCESSING
ctx4.emit('voice/end')
check('voice/end → PROCESSING', ctx4.voice.state.current === 'PROCESSING')

// agent 输出 → 自动 SPEAKING（需绑定 agent + 匹配 session）
ctx4.voice.bindVoiceAgent('session-s1')
await ctx4.emit('session/event', { id: 'session-s1' }, {
  type: 'assistant/message',
  data: { message: { content: [{ type: 'text', text: '回复内容' }] } },
})
check('voice/output/final 自动推进 PROCESSING → SPEAKING', ctx4.voice.state.current === 'SPEAKING')

// SPEAKING → IDLE（播放完成显式推进）
ctx4.voice.state.enter('IDLE', 'speaker-done')
check('播放完成显式 enter(IDLE)', ctx4.voice.state.current === 'IDLE')

// 非法转移拒绝
const rejected = ctx4.voice.state.enter('SPEAKING', 'illegal')
check('非法转移 IDLE→SPEAKING 被拒绝', rejected === false && ctx4.voice.state.current === 'IDLE')

// interrupt：LISTENING → INTERRUPTED
ctx4.emit('voice/start')
ctx4.emit('voice/interrupt', { reason: 'barge-in' })
check('LISTENING → interrupt → INTERRUPTED', ctx4.voice.state.current === 'INTERRUPTED')

// INTERRUPTED → 新一轮 LISTENING
ctx4.emit('voice/start')
check('INTERRUPTED → start → LISTENING', ctx4.voice.state.current === 'LISTENING')

// voice/state 事件 payload 完整
const lastState = stateEvents.at(-1)
check('voice/state 事件带 state/previous/source', lastState?.state === 'LISTENING' && typeof lastState?.previous === 'string' && typeof lastState?.source === 'string')
const seen = new Set(stateEvents.map((s) => s.state))
check('状态事件覆盖主要状态', ['LISTENING', 'PROCESSING', 'SPEAKING', 'INTERRUPTED'].every((s) => seen.has(s)), [...seen].join(','))

console.log(`\n=== 结果: ${failures === 0 ? '全部通过' : failures + ' 项失败'} ===`)
process.exit(failures === 0 ? 0 : 1)
