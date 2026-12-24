#!/usr/bin/env node
// dsh-voice-runtime EdgeTTSProvider 真实网络验证
// 链路：Agent 回复 → voice/output/final → EdgeTTSProvider → SpeakerProvider 播放
// 需要外网访问 speech.platform.bing.com（中国大陆一般可达）。
import { Context } from '~/.dsh/profiles/node_modules/@deepseek-ai/cordis/lib/index.js'
import { apply, name } from '~/.dsh/profiles/web/node_modules/dsh-voice-runtime/voice.js'
import { EdgeTTSProvider } from '~/.dsh/profiles/web/node_modules/dsh-voice-runtime/providers/tts/edge.js'
import { MockSpeakerProvider } from '~/.dsh/profiles/web/node_modules/dsh-voice-runtime/providers/speaker/mock.js'

let failures = 0
function check(label, ok, detail = '') {
  const mark = ok ? 'PASS' : 'FAIL'
  if (!ok) failures += 1
  console.log(`  [${mark}] ${label}${detail ? ` — ${detail}` : ''}`)
}

console.log(`=== EdgeTTSProvider 真实网络验证 (${name}) ===\n`)

const ctx = new Context()
ctx.logger = { info: (...a) => console.log('[INFO]', ...a), warn: (...a) => console.log('[WARN]', ...a), error: (...a) => console.log('[ERROR]', ...a) }

// 绑定 agent（模拟 Agent 已存在），以便 voice/output/final 转发
const fakeAgent = { id: 'session-edge', session: { id: 'session-edge' }, followup: () => {} }
ctx.agents = { roots: () => [fakeAgent], get: (id) => (id === fakeAgent.id ? fakeAgent : undefined) }

// 应用插件（注册 voice runtime）
apply(ctx)
ctx.voice.bindVoiceAgent('session-edge')

// 注册方式（用户要求）：ctx.voice.tts.register(edgeTTSProvider)
const edge = new EdgeTTSProvider({ voice: 'zh-CN-XiaoxiaoNeural', rate: 1.0 })
ctx.voice.tts.register(edge)
check('ctx.voice.tts.register(edgeTTSProvider) 注册成功', ctx.voice.tts.activeId === 'edge-tts', ctx.voice.tts.activeId)

// 注册 speaker（mock，不真实出声）
const speaker = new MockSpeakerProvider()
ctx.voice.speaker.register(speaker)
ctx.voice.speaker.setActive('mock-speaker')
check('speaker provider 已注册', ctx.voice.speaker.activeId === 'mock-speaker')

// 捕获 tts 路由来源
const ttsProvidersSeen = []
ctx.on('voice/tts/result', (payload) => ttsProvidersSeen.push(payload?.provider))

// 编排：voice/output/final → EdgeTTS → speaker 播放
const played = []
const pending = []
ctx.on('voice/output/final', ({ text }) => {
  const run = (async () => {
    const audio = await ctx.voice.tts.synthesize(text, { rate: 1.0 })
    await ctx.voice.speaker.play(audio)
    played.push({ text, audio })
  })()
  pending.push(run)
})

// 模拟 Agent 回复（真实链路中来自 session/event）
const agentReply = '好的，我已经为你安排好了本周的训练计划。'
await ctx.emit('session/event', { id: 'session-edge' }, {
  type: 'assistant/message',
  data: { message: { content: [{ type: 'text', text: agentReply }] } },
})
await Promise.all(pending)

console.log('\n① Agent → voice/output/final')
check('voice/output/final 事件已捕获', played.length >= 1, `played=${played.length}`)

console.log('\n② EdgeTTSProvider.synthesize (中文)')
if (played[0]) {
  const { text, audio } = played[0]
  check('合成文本与 Agent 回复一致', text === agentReply)
  check('返回 AudioOutput (audio/mpeg MP3)', audio.mimeType === 'audio/mpeg', audio.mimeType)
  check('MP3 数据非空', audio.data.byteLength > 1000, `${audio.data.byteLength} bytes`)
  const magic = Buffer.from(audio.data).subarray(0, 3).toString('hex')
  check('MP3 帧头合法 (fff...)', magic.startsWith('fff'), `0x${magic}`)
  check('meta 带 voice/rate/language', audio.metadata?.voice === 'zh-CN-XiaoxiaoNeural' && audio.metadata?.rate === 1 && audio.metadata?.language === 'zh-CN')
  check('speaker.play 收到该音频', speaker.lastPlayed?.output === audio)
}

console.log('\n③ voice 选择（男声）')
const male = await ctx.voice.tts.synthesize('你好，我是云希。', { voice: 'zh-CN-YunxiNeural' })
check('voice 切换为男声', male.metadata?.voice === 'zh-CN-YunxiNeural' && male.data.byteLength > 1000, male.metadata?.voice)

console.log('\n④ rate 参数（1.5 快 / 0.75 慢）')
const fast = await ctx.voice.tts.synthesize('这是一个语速测试', { rate: 1.5 })
const slow = await ctx.voice.tts.synthesize('这是一个语速测试', { rate: 0.75 })
check('rate 1.5 快于 rate 0.75', fast.data.byteLength < slow.data.byteLength, `${fast.data.byteLength} < ${slow.data.byteLength}`)
check('meta.rate 透传', fast.metadata?.rate === 1.5 && slow.metadata?.rate === 0.75)

console.log('\n⑤ 经 ctx.voice.tts 路由到 edge-tts')
check('voice/tts/result 的 provider 为 edge-tts', ttsProvidersSeen.every((p) => p === 'edge-tts') && ttsProvidersSeen.length > 0, ttsProvidersSeen.join(','))

console.log(`\n=== 结果: ${failures === 0 ? '全部通过' : failures + ' 项失败'} ===`)
process.exit(failures === 0 ? 0 : 1)
