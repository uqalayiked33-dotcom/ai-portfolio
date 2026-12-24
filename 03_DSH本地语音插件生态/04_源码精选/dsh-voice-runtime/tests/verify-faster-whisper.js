#!/usr/bin/env node
// FasterWhisperProvider 验证：真实 ASR 全链路
//   音频文件(mp3) → faster-whisper → voice/input → Agent → EdgeTTS → Speaker
// 依赖：
//   1. venv: ~/.cache/dsh-faster-whisper-venv（含 faster-whisper）
//   2. 模型: ~/.cache/dsh-whisper-models/{small|tiny}（优先 small，缺失回退 tiny）
//   3. 外网（EdgeTTS 合成测试音频，中国大陆可达）
import fs from 'node:fs'
import path from 'node:path'
import { homedir } from 'node:os'
import { Context } from '~/.dsh/profiles/node_modules/@deepseek-ai/cordis/lib/index.js'
import { apply, name } from '~/.dsh/profiles/web/node_modules/dsh-voice-runtime/voice.js'
import { FasterWhisperProvider } from '~/.dsh/profiles/web/node_modules/dsh-voice-runtime/providers/asr/faster-whisper/provider.js'
import { EdgeTTSProvider } from '~/.dsh/profiles/web/node_modules/dsh-voice-runtime/providers/tts/edge.js'
import { MockSpeakerProvider } from '~/.dsh/profiles/web/node_modules/dsh-voice-runtime/providers/speaker/mock.js'

let failures = 0
function check(label, ok, detail = '') {
  const mark = ok ? 'PASS' : 'FAIL'
  if (!ok) failures += 1
  console.log(`  [${mark}] ${label}${detail ? ` — ${detail}` : ''}`)
}

// ── 前置检查 ────────────────────────────────────────────────────────
console.log(`=== FasterWhisperProvider 真实 ASR 验证 (${name}) ===\n`)
const home = homedir()
const venvPython = path.join(home, '.cache/dsh-faster-whisper-venv/bin/python')
const modelRoot = path.join(home, '.cache/dsh-whisper-models')
const model = fs.existsSync(path.join(modelRoot, 'small', 'model.bin'))
  ? 'small'
  : fs.existsSync(path.join(modelRoot, 'tiny', 'model.bin'))
    ? 'tiny'
    : null

console.log('  环境：', venvPython, fs.existsSync(venvPython) ? '✓' : '✗')
console.log('  模型：', model ?? '（未找到，请先下载 tiny/small 到 ~/.cache/dsh-whisper-models/）')
if (!fs.existsSync(venvPython) || !model) {
  console.log('\n缺少运行环境，跳过真实推理（provider 本身可加载）。')
  console.log('  准备：python3 -m venv ~/.cache/dsh-faster-whisper-venv && ~/.cache/dsh-faster-whisper-venv/bin/pip install faster-whisper')
  process.exit(2)
}

const ctx = new Context()
ctx.logger = { info: () => {}, warn: (...a) => console.log('[WARN]', ...a), error: (...a) => console.log('[ERROR]', ...a) }

// mock agent
const followed = []
const fakeAgent = { id: 'session-asr', session: { id: 'session-asr' }, followup: (m) => followed.push(m) }
ctx.agents = { roots: () => [fakeAgent], get: (id) => (id === fakeAgent.id ? fakeAgent : undefined) }
apply(ctx)
ctx.voice.bindVoiceAgent('session-asr')

// 注册 provider
const whisper = new FasterWhisperProvider({ model, language: 'zh', pythonBin: venvPython, modelDir: modelRoot })
ctx.voice.asr.register(whisper)
check('ctx.voice.asr.register(fasterWhisper) 注册成功', ctx.voice.asr.activeId === 'faster-whisper', ctx.voice.asr.activeId)

const edge = new EdgeTTSProvider({ voice: 'zh-CN-XiaoxiaoNeural' })
ctx.voice.tts.register(edge)
const speaker = new MockSpeakerProvider()
ctx.voice.speaker.register(speaker)
ctx.voice.speaker.setActive('mock-speaker')

// 捕获 agent 输出 → 自动走 EdgeTTS → speaker
const ttsRuns = []
const ttsPending = []
ctx.on('voice/output/final', ({ text }) => {
  const run = (async () => {
    const audio = await ctx.voice.tts.synthesize(text)
    await ctx.voice.speaker.play(audio)
    ttsRuns.push({ text, audio })
  })()
  ttsPending.push(run)
})

// ── ① 生成测试音频（EdgeTTS 合成 mp3）────────────────────────────────
console.log(`\n① 生成测试音频（EdgeTTS → mp3，模型=${model}）`)
const sourceSentence = '你好，世界。欢迎使用语音助手。'
const synth = await edge.synthesize(sourceSentence)
check('测试音频合成成功 (mp3)', synth.mimeType === 'audio/mpeg' && synth.data.byteLength > 1000, `${synth.data.byteLength} bytes`)
const audioInput = { mimeType: 'audio/mpeg', data: synth.data, metadata: { source: 'blob' } }

// ── ② faster-whisper 识别 ───────────────────────────────────────────
console.log('\n② faster-whisper 识别 (audio → text)')
const started = Date.now()
const asrResult = await ctx.voice.asr.transcribe(audioInput, { language: 'zh' })
const elapsed = ((Date.now() - started) / 1000).toFixed(1)
check('返回 ASRResult 结构', typeof asrResult.text === 'string' && asrResult.text.length > 0)
check('识别文本非空', asrResult.text.length > 0, `"${asrResult.text.slice(0, 30)}"`)
check('confidence 在 0..1', typeof asrResult.confidence === 'number' && asrResult.confidence > 0 && asrResult.confidence <= 1, asrResult.confidence?.toFixed(3))
check('segments 带时间戳', Array.isArray(asrResult.segments) && asrResult.segments.length >= 1 && typeof asrResult.segments[0]?.startMs === 'number')
check('meta 带模型/语言', asrResult.meta?.provider === 'faster-whisper' && asrResult.meta?.model?.includes(model) && asrResult.meta?.language === 'zh')
check('耗时合理', elapsed < 120, `${elapsed}s`)

// ── ③ voice/input → Agent ───────────────────────────────────────────
console.log('\n③ voice/input → Agent')
const beforeFollow = followed.length
await ctx.emit('voice/input', { text: asrResult.text })
check('agent.followup 被调用', followed.length === beforeFollow + 1)
check('注入文本与识别一致', followed.at(-1)?.content?.[0]?.text === asrResult.text)

// ── ④ Agent → voice/output/final → EdgeTTS → Speaker ────────────────
console.log('\n④ Agent → EdgeTTS → Speaker')
const agentReply = `你说的是：「${asrResult.text}」。已收到。`
await ctx.emit('session/event', { id: 'session-asr' }, {
  type: 'assistant/message',
  data: { message: { content: [{ type: 'text', text: agentReply }] } },
})
await Promise.all(ttsPending)
check('voice/output/final → EdgeTTS → speaker 完成', ttsRuns.length >= 1 && ttsRuns[0]?.audio?.mimeType === 'audio/mpeg', `tts=${ttsRuns.length}`)
check('TTS 文本包含识别结果', ttsRuns[0]?.text?.includes(asrResult.text.slice(0, 6)))

// ── wav 支持验证（pyav 转码 mp3 → wav 后真实识别）─────────────────
console.log('\n⑤ 格式支持：wav')
const { tmpdir } = await import('node:os')
const { writeFile: writeFileP } = await import('node:fs/promises')
const wavPath = path.join(tmpdir(), 'dsh-asr-input.wav')
const convScript = `import av
inp = av.open(${JSON.stringify(wavPath + '.mp3')})
out = av.open(${JSON.stringify(wavPath)}, 'w')
s = inp.streams.audio[0]
os_ = out.add_stream('pcm_s16le', rate=s.codec_context.sample_rate)
for frame in inp.decode(s):
    for pkt in os_.encode(frame):
        out.mux(pkt)
for pkt in os_.encode(None):
    out.mux(pkt)
out.close()
`
const { execFile } = await import('node:child_process')
const { promisify } = await import('node:util')
const execFileAsync = promisify(execFile)
fs.writeFileSync(wavPath + '.mp3', Buffer.from(synth.data))
const convScriptPath = wavPath + '.py'
fs.writeFileSync(convScriptPath, convScript)
await execFileAsync(venvPython, [convScriptPath])
fs.unlinkSync(convScriptPath)
fs.unlinkSync(wavPath + '.mp3')
const wavInput = { mimeType: 'audio/wav', data: fs.readFileSync(wavPath), metadata: { source: 'file' } }
const wavResult = await ctx.voice.asr.transcribe(wavInput, { language: 'zh' })
fs.unlinkSync(wavPath)
check('wav 输入识别成功', typeof wavResult.text === 'string' && wavResult.text.length > 0, `"${wavResult.text.slice(0, 20)}"`)
check('wav 与 mp3 识别文本一致', wavResult.text === asrResult.text, wavResult.text.slice(0, 20))

console.log(`\n=== 结果: ${failures === 0 ? '全部通过' : failures + ' 项失败'} ===`)
process.exit(failures === 0 ? 0 : 1)
