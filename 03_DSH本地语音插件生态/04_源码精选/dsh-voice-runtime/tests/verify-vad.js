// ── VAD Provider 验证脚本 ──────────────────────────────────────────
// 测试 VAD Provider 接口、MockVADProvider、voice.vad API。
// ──────────────────────────────────────────────────────────────────

import { Context } from '~/.dsh/profiles/node_modules/@deepseek-ai/cordis/lib/index.js'
import { apply } from '~/.dsh/profiles/web/node_modules/dsh-voice-runtime/voice.js'
import { MockVADProvider } from '~/.dsh/profiles/web/node_modules/dsh-voice-runtime/providers/vad/mock.js'

let failures = 0
function check(label, ok, detail = '') {
  const mark = ok ? 'PASS' : 'FAIL'
  if (!ok) failures += 1
  console.log(`  [${mark}] ${label}${detail ? ` — ${detail}` : ''}`)
}

console.log('=== VAD Provider 验证 (dsh-voice-runtime) ===\n')

// ── 0. 搭建环境 ──────────────────────────────────────────────────
const ctx = new Context()
ctx.logger = { info: () => {}, warn: () => {}, error: () => {} }
apply(ctx)

// ── 1. API 存在性 ──────────────────────────────────────────────────
console.log('A. VAD Provider API')
check('ctx.voice.vad 存在', !!ctx.voice.vad)
check('ctx.voice.vad.register 是函数', typeof ctx.voice.vad.register === 'function')
check('ctx.voice.vad.registerMock 是函数', typeof ctx.voice.vad.registerMock === 'function')
check('ctx.voice.vad.setActive 是函数', typeof ctx.voice.vad.setActive === 'function')
check('ctx.voice.vad.detect 是函数', typeof ctx.voice.vad.detect === 'function')
check('ctx.voice.vad.list 存在', Array.isArray(ctx.voice.vad.list))

// ── 2. MockVADProvider 单元测试 ────────────────────────────────────
console.log('\nB. MockVADProvider 单元')
const mockVAD = new MockVADProvider()
check('mockVAD.id === "mock-vad"', mockVAD.id === 'mock-vad')
check('mockVAD.displayName 存在', !!mockVAD.displayName)

// 大 data → speaking
const largeInput = { mimeType: 'audio/wav', data: new ArrayBuffer(200) }
const result1 = mockVAD.detect(largeInput)
check('大 data → isSpeaking=true', result1.isSpeaking === true)
check('confidence 在 0..1', result1.confidence >= 0 && result1.confidence <= 1)
check('timestamp 存在', typeof result1.timestamp === 'number')
check('meta.provider === "mock-vad"', result1.meta?.provider === 'mock-vad')

// 小 data → silence
const smallInput = { mimeType: 'audio/wav', data: new ArrayBuffer(10) }
const result2 = mockVAD.detect(smallInput)
check('小 data → isSpeaking=false', result2.isSpeaking === false)

// ── 3. sequence 模式 ──────────────────────────────────────────────
console.log('\nC. MockVADProvider sequence 模式')
const seqVAD = new MockVADProvider({ sequence: [true, false, true] })
const seq1 = seqVAD.detect(largeInput)
const seq2 = seqVAD.detect(largeInput)
const seq3 = seqVAD.detect(largeInput)
const seq4 = seqVAD.detect(largeInput)
check('sequence[0]=true', seq1.isSpeaking === true)
check('sequence[1]=false', seq2.isSpeaking === false)
check('sequence[2]=true', seq3.isSpeaking === true)
check('sequence[3] 循环回 true', seq4.isSpeaking === true)

// ── 4. 注册 & 激活 ────────────────────────────────────────────────
console.log('\nD. Provider 注册 & 激活')
ctx.voice.vad.register(new MockVADProvider())
check('注册后 list 包含 mock-vad', ctx.voice.vad.list.includes('mock-vad'))
check('注册后 activeId 为 mock-vad', ctx.voice.vad.activeId === 'mock-vad')

const mockVAD2 = new MockVADProvider({ id: 'mock-vad-2' })
ctx.voice.vad.register(mockVAD2)
check('注册第二个不改变 active（首个已激活）', ctx.voice.vad.activeId === 'mock-vad')

// setActive
const switched = ctx.voice.vad.setActive('mock-vad-2')
check('setActive 到已注册 provider 返回 true', switched === true)
check('切换后 activeId 变更', ctx.voice.vad.activeId === 'mock-vad-2')

const failed = ctx.voice.vad.setActive('unknown-vad')
check('setActive 未知 provider 返回 false', failed === false)
check('setActive 失败后 active 不变', ctx.voice.vad.activeId === 'mock-vad-2')

// ── 5. detect 功能 ────────────────────────────────────────────────
console.log('\nE. vad.detect 功能')
const detectResult = ctx.voice.vad.detect(largeInput)
check('detect 返回 VADResult 结构', typeof detectResult?.isSpeaking === 'boolean')
check('detect 使用 active provider', detectResult.meta?.provider === 'mock-vad-2')

// ── 6. 无 provider 时 detect 抛错 ──────────────────────────────────
console.log('\nF. 无 provider 时 detect 抛错')
const ctx2 = new Context()
ctx2.logger = { info: () => {}, warn: () => {}, error: () => {} }
apply(ctx2)
let threw = false
try { ctx2.voice.vad.detect(largeInput) } catch { threw = true }
check('无 VAD provider 时 detect 抛错', threw)

// ── 7. registerMock 便捷方法 ───────────────────────────────────────
console.log('\nG. registerMock 便捷方法')
ctx2.voice.vad.registerMock()
check('registerMock 注册并激活 mock-vad', ctx2.voice.vad.activeId === 'mock-vad')
const mockResult = ctx2.voice.vad.detect(largeInput)
check('registerMock 后 detect 正常', mockResult.meta?.provider === 'mock-vad')

// ── 8. speaking 检测场景模拟 ───────────────────────────────────────
console.log('\nH. Speaking 检测场景')
const speakingVAD = new MockVADProvider({ sequence: [true, true, true, false, false] })
const frames = [
  { mimeType: 'audio/wav', data: new ArrayBuffer(500) },
  { mimeType: 'audio/wav', data: new ArrayBuffer(600) },
  { mimeType: 'audio/wav', data: new ArrayBuffer(400) },
  { mimeType: 'audio/wav', data: new ArrayBuffer(10) },
  { mimeType: 'audio/wav', data: new ArrayBuffer(5) },
]
const results = frames.map(f => speakingVAD.detect(f))
check('连续 3 帧 speaking', results.slice(0, 3).every(r => r.isSpeaking === true))
check('2 帧 silence', results.slice(3).every(r => r.isSpeaking === false))

// ── 9. 与现有 API 兼容 ────────────────────────────────────────────
console.log('\nI. 现有 API 兼容性')
check('voice.state.current 存在', typeof ctx.voice.state.current === 'string')
check('voice.asr.transcribe 存在', typeof ctx.voice.asr.transcribe === 'function')
check('voice.tts.synthesize 存在', typeof ctx.voice.tts.synthesize === 'function')
check('voice.mic.captureOnce 存在', typeof ctx.voice.mic.captureOnce === 'function')
check('voice.speaker.play 存在', typeof ctx.voice.speaker.play === 'function')
check('voice.orchestrator.start 存在', typeof ctx.voice.orchestrator.start === 'function')
check('voice.vad.detect 存在', typeof ctx.voice.vad.detect === 'function')

console.log(`\n=== 结果: ${failures === 0 ? '全部通过' : failures + ' 项失败'} ===`)
process.exit(failures === 0 ? 0 : 1)
