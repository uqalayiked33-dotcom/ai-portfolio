// ── Streaming TTS 验证脚本 ────────────────────────────────────────
// 测试 MockStreamingTTSProvider 的流式输出能力。
// ──────────────────────────────────────────────────────────────────

import { MockStreamingTTSProvider } from '~/.dsh/profiles/web/node_modules/dsh-voice-runtime/providers/tts/streaming/mock.js'

let failures = 0
function check(label, ok, detail = '') {
  const mark = ok ? 'PASS' : 'FAIL'
  if (!ok) failures += 1
  console.log(`  [${mark}] ${label}${detail ? ` — ${detail}` : ''}`)
}

console.log('=== Streaming TTS 验证 (dsh-voice-runtime) ===\n')

const text = '你好，世界！'

// ── 1. API 存在性 ──────────────────────────────────────────────────
console.log('A. MockStreamingTTSProvider API')
const provider = new MockStreamingTTSProvider()
check('provider.id 存在', typeof provider.id === 'string')
check('provider.synthesize 是函数', typeof provider.synthesize === 'function')
check('provider.synthesizeStream 是函数', typeof provider.synthesizeStream === 'function')
check('provider.cancel 是函数', typeof provider.cancel === 'function')

// ── 2. synthesize 一次性合成 ──────────────────────────────────────
console.log('\nB. synthesize 一次性合成')
const result = await provider.synthesize(text)
check('synthesize 返回 AudioOutput 结构', typeof result?.mimeType === 'string')
check('synthesize mimeType 非空', result.mimeType.length > 0)
check('synthesize data 存在', result.data instanceof ArrayBuffer)
check('synthesize metadata 存在', typeof result.metadata === 'object')

// ── 3. synthesizeStream 流式输出 ──────────────────────────────────
console.log('\nC. synthesizeStream 流式输出')
const chunks = []
const streamProvider = new MockStreamingTTSProvider({ chunkCount: 4, delayMs: 30 })

for await (const chunk of streamProvider.synthesizeStream(text)) {
  chunks.push(chunk)
}

check('stream 输出 4 个 chunk', chunks.length === 4)
check('每个 chunk 有 data', chunks.every(c => c.data instanceof ArrayBuffer))
check('每个 chunk 有 mimeType', chunks.every(c => typeof c.mimeType === 'string'))
check('前 3 个 chunk final=false', chunks.slice(0, 3).every(c => c.final === false))
check('最后一个 chunk final=true', chunks.at(-1).final === true)

// ── 4. cancel 取消流 ──────────────────────────────────────────────
console.log('\nD. cancel 取消流')
const chunks2 = []
const cancelProvider = new MockStreamingTTSProvider({ chunkCount: 10, delayMs: 50 })

const stream2 = cancelProvider.synthesizeStream(text)
// 读取第一个 chunk 后取消
for await (const chunk of stream2) {
  chunks2.push(chunk)
  if (chunks2.length === 1) {
    cancelProvider.cancel()
  }
}

check('cancel 后 chunk 数量 < 10', chunks2.length < 10)
check('cancel 后有输出（至少 1 个 chunk）', chunks2.length >= 1)

// ── 5. 自定义参数 ──────────────────────────────────────────────────
console.log('\nE. 自定义参数')
const customProvider = new MockStreamingTTSProvider({
  id: 'custom-tts',
  chunkCount: 2,
  delayMs: 10,
  chunkSize: 200,
})

const customChunks = []
for await (const chunk of customProvider.synthesizeStream(text)) {
  customChunks.push(chunk)
}

check('自定义 chunkCount=2', customChunks.length === 2)
check('自定义 chunkSize=200', customChunks.every(c => c.data.byteLength === 200))

// ── 6. 多次调用 ────────────────────────────────────────────────────
console.log('\nF. 多次调用')
const multiProvider = new MockStreamingTTSProvider({ chunkCount: 2, delayMs: 10 })
const allChunks = []

for (let i = 0; i < 3; i++) {
  for await (const chunk of multiProvider.synthesizeStream(`文本${i}`)) {
    allChunks.push({ call: i, chunk })
  }
}

check('多次调用各自输出', allChunks.length === 6)
check('每次调用独立', allChunks.filter(c => c.call === 0).length === 2)

// ── 7. AsyncIterable 协议 ──────────────────────────────────────────
console.log('\nG. AsyncIterable 协议')
const asyncProvider = new MockStreamingTTSProvider({ chunkCount: 2, delayMs: 10 })
const stream = asyncProvider.synthesizeStream(text)

check('synthesizeStream 返回 AsyncIterable', typeof stream[Symbol.asyncIterator] === 'function')
check('有 next 方法', typeof stream.next === 'function')

const first = await stream.next()
check('next() 返回 { value, done }', typeof first.value === 'object' && typeof first.done === 'boolean')
check('first.value 有 data', first.value.data instanceof ArrayBuffer)

console.log(`\n=== 结果: ${failures === 0 ? '全部通过' : failures + ' 项失败'} ===`)
process.exit(failures === 0 ? 0 : 1)
