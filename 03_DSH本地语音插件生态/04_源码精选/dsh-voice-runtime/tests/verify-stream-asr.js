// ── Streaming ASR 验证脚本 ────────────────────────────────────────
// 测试 MockStreamingASRProvider 的流式输出能力。
// ──────────────────────────────────────────────────────────────────

import { MockStreamingASRProvider } from '~/.dsh/profiles/web/node_modules/dsh-voice-runtime/providers/asr/streaming/mock.js'

let failures = 0
function check(label, ok, detail = '') {
  const mark = ok ? 'PASS' : 'FAIL'
  if (!ok) failures += 1
  console.log(`  [${mark}] ${label}${detail ? ` — ${detail}` : ''}`)
}

console.log('=== Streaming ASR 验证 (dsh-voice-runtime) ===\n')

const largeInput = { mimeType: 'audio/wav', data: new ArrayBuffer(500) }
const smallInput = { mimeType: 'audio/wav', data: new ArrayBuffer(10) }
const emptyInput = { mimeType: 'audio/wav', data: new ArrayBuffer(0) }

// ── 1. API 存在性 ──────────────────────────────────────────────────
console.log('A. MockStreamingASRProvider API')
const provider = new MockStreamingASRProvider()
check('provider.id 存在', typeof provider.id === 'string')
check('provider.transcribe 是函数', typeof provider.transcribe === 'function')
check('provider.transcribeStream 是函数', typeof provider.transcribeStream === 'function')

// ── 2. transcribe 一次性识别 ──────────────────────────────────────
console.log('\nB. transcribe 一次性识别')
const result = await provider.transcribe(largeInput)
check('transcribe 返回 ASRResult 结构', typeof result?.text === 'string')
check('transcribe 文本非空', result.text.length > 0)
check('transcribe confidence 在 0..1', result.confidence >= 0 && result.confidence <= 1)
check('transcribe segments 存在', Array.isArray(result.segments))

// ── 3. transcribeStream 流式输出 ──────────────────────────────────
console.log('\nC. transcribeStream 流式输出')
const partials = []
const finalResults = []
const errors = []

const stream = provider.transcribeStream(largeInput, {
  onPartial: (text, isFinal) => {
    partials.push({ text, isFinal })
  },
  onFinal: (result) => {
    finalResults.push(result)
  },
  onError: (err) => {
    errors.push(err)
  },
})

// 等待流完成
await new Promise((resolve) => setTimeout(resolve, 300))

check('partial 连续输出', partials.length >= 3)
check('partial 文本递增', partials.every((p, i) => i === 0 || p.text.length >= partials[i - 1].text.length))
check('partial isFinal=false', partials.every((p) => p.isFinal === false))
check('final 结果触发', finalResults.length === 1)
check('final 文本完整', finalResults[0]?.text === '你好世界！')
check('无 error', errors.length === 0)

// ── 4. cancel 取消流 ──────────────────────────────────────────────
console.log('\nD. cancel 取消流')
const partials2 = []
const finalResults2 = []

const provider2 = new MockStreamingASRProvider({ delayMs: 100 })
const stream2 = provider2.transcribeStream(largeInput, {
  onPartial: (text, isFinal) => partials2.push({ text, isFinal }),
  onFinal: (result) => finalResults2.push(result),
})

// 等待 50ms 后取消（应只有 1 个 partial）
await new Promise((resolve) => setTimeout(resolve, 50))
stream2.cancel()
await new Promise((resolve) => setTimeout(resolve, 200))

check('cancel 后 partial 数量 < 3', partials2.length < 3)
check('cancel 后无 final', finalResults2.length === 0)

// ── 5. 空输入处理 ──────────────────────────────────────────────────
console.log('\nE. 空输入处理')
const errors3 = []
const stream3 = provider.transcribeStream(emptyInput, {
  onError: (err) => errors3.push(err),
})
await new Promise((resolve) => setTimeout(resolve, 50))
check('空输入触发 onError', errors3.length === 1)
check('error 消息包含 empty', errors3[0]?.message?.includes('empty'))

// ── 6. 多 chunk 输入（顺序调用） ──────────────────────────────────
console.log('\nF. 多 chunk 输入（顺序调用）')
const allPartials = []
const allFinals = []

for (let i = 0; i < 3; i++) {
  const chunkInput = { mimeType: 'audio/wav', data: new ArrayBuffer(100 * (i + 1)) }
  provider.transcribeStream(chunkInput, {
    onPartial: (text, isFinal) => allPartials.push({ chunk: i, text, isFinal }),
    onFinal: (result) => allFinals.push({ chunk: i, result }),
  })
}
await new Promise((resolve) => setTimeout(resolve, 300))

check('多 chunk 各自输出 partial', allPartials.length >= 9)
check('多 chunk 各自输出 final', allFinals.length === 3)

// ── 7. 自定义 sequence ────────────────────────────────────────────
console.log('\nG. 自定义 sequence')
const customProvider = new MockStreamingASRProvider({
  sequence: ['第一段', '第二段'],
  delayMs: 10,
})
const customPartials = []
const customFinals = []

customProvider.transcribeStream(largeInput, {
  onPartial: (text, isFinal) => customPartials.push({ text, isFinal }),
  onFinal: (result) => customFinals.push(result),
})
await new Promise((resolve) => setTimeout(resolve, 100))

check('自定义 sequence partial 数量 = 2', customPartials.length === 2)
check('自定义 sequence partial[0]', customPartials[0]?.text === '第一段')
check('自定义 sequence partial[1]', customPartials[1]?.text === '第一段第二段')
check('自定义 sequence final', customFinals[0]?.text === '第一段第二段')

// ── 8. cancel 后不再输出 ──────────────────────────────────────────
console.log('\nH. cancel 后不再输出')
const provider3 = new MockStreamingASRProvider({ delayMs: 50 })
const partials4 = []

// 创建流并立即取消
const control = provider3.transcribeStream(largeInput, {
  onPartial: (text) => {
    partials4.push(text)
  },
})
// 不等待，立即取消
control.cancel()
await new Promise((resolve) => setTimeout(resolve, 200))

check('cancel 后无 partial', partials4.length === 0)

console.log(`\n=== 结果: ${failures === 0 ? '全部通过' : failures + ' 项失败'} ===`)
process.exit(failures === 0 ? 0 : 1)
