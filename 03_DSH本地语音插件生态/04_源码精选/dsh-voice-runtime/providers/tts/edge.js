/**
 * EdgeTTSProvider —— 微软 Edge「朗读」在线语音合成（真实 TTS）。
 *
 * 无需 API Key、无需 Windows/Edge。基于 Edge ReadAloud 的 WebSocket 服务：
 *   wss://speech.platform.bing.com/consumer/speech/synthesize/readaloud/edge/v1
 *
 * 说明：这是对微软公开浏览器朗读接口的客户端封装，仅供学习/个人用途；
 * 生产使用请评估服务条款与稳定性，或换用正式付费 TTS（见 providers/tts/provider.ts）。
 *
 * 能力：
 *   - 中文及多语言（voice 决定，默认 zh-CN-XiaoxiaoNeural 女声）
 *   - voice 选择（options.voice，如 'zh-CN-YunxiNeural' 男声）
 *   - rate 语速（options.rate 倍率，1.0 正常，1.5 → +50%）
 *   - 输出 MP3（audio/mpeg）AudioOutput
 *
 * 认证：Sec-MS-GEC 通过 URL 查询参数传递（SHA-256(ticks+token)，与社区
 * msedge-tts 同方案），headers 只需 User-Agent 与 Origin。
 *
 * 依赖：ws（经 DSH 扁平闭包 $DSH_HOME/profiles/node_modules 解析，无需单独安装）。
 */

import { createHash, randomUUID } from 'node:crypto'
import { WebSocket } from 'ws'

const EDGE_WSS = 'wss://speech.platform.bing.com/consumer/speech/synthesize/readaloud/edge/v1'
const CLIENT_TOKEN = '6A5AA1D4EAFF4E9FB37E23D68491D6F4'
const SEC_MS_GEC_VERSION = '1-143.0.3650.96'
const USER_AGENT =
  'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36 Edg/143.0.0.0'
const ORIGIN = 'chrome-extension://jdiccldimpdaibmpdkjnbmckianbfold'
const AUDIO_FORMAT = 'audio-24khz-48kbitrate-mono-mp3'
const DEFAULT_VOICE = 'zh-CN-XiaoxiaoNeural'

/** 生成 Sec-MS-GEC token（SHA-256(ticks + token)，5 分钟有效窗口）。 */
export function generateSecMsGec(nowMs = Date.now()) {
  const ticks = Math.floor(nowMs / 1000) + 11644473600
  const rounded = ticks - (ticks % 300)
  const windowsTicks = rounded * 10_000_000
  return createHash('sha256')
    .update(`${windowsTicks}${CLIENT_TOKEN}`)
    .digest('hex')
    .toUpperCase()
}

/** XML 转义（SSML 文本与属性）。 */
function escapeXml(value) {
  return String(value).replace(/[<>&'"]/g, (c) =>
    ({ '<': '&lt;', '>': '&gt;', '&': '&amp;', "'": '&apos;', '"': '&quot;' })[c],
  )
}

/** rate 倍率 → SSML 百分比字符串（1.0→+0%，1.5→+50%，0.8→-20%）。 */
function formatRate(rate) {
  const percent = Math.round((rate - 1) * 100)
  return `${percent >= 0 ? '+' : ''}${percent}%`
}

export class EdgeTTSProvider {
  constructor(options = {}) {
    this.id = 'edge-tts'
    this.displayName = 'Edge TTS (online)'
    /** @type {import('./provider.ts').EdgeTTSOptions} */
    this.options = options
  }

  /**
   * 合成：text → AudioOutput（audio/mpeg MP3）。
   * @param {string} text 待合成文本
   * @param {{voice?: string, rate?: number, language?: string, timeoutMs?: number}} [options]
   * @returns {Promise<{mimeType: string, data: ArrayBuffer, metadata: object}>}
   */
  async synthesize(text, options = {}) {
    if (!text || !text.trim()) throw new Error('edge-tts: text is required')
    const voice = options.voice ?? this.options.voice ?? DEFAULT_VOICE
    const rate = options.rate ?? this.options.rate ?? 1
    const language = options.language ?? this.options.language ?? voice.slice(0, 5)
    const timeoutMs = options.timeoutMs ?? this.options.timeoutMs ?? 30_000

    const audio = await this.requestAudio(text, { voice, rate, language, timeoutMs })
    return {
      mimeType: 'audio/mpeg',
      data: audio,
      metadata: { voice, rate, language, provider: 'edge-tts' },
    }
  }

  requestAudio(text, { voice, rate, language, timeoutMs }) {
    return new Promise((resolve, reject) => {
      const url = `${EDGE_WSS}?TrustedClientToken=${CLIENT_TOKEN}` +
        `&Sec-MS-GEC=${generateSecMsGec()}&Sec-MS-GEC-Version=${SEC_MS_GEC_VERSION}` +
        `&ConnectionId=${randomUUID().replaceAll('-', '')}`
      const chunks = []
      let settled = false

      const ws = new WebSocket(url, {
        headers: {
          'User-Agent': USER_AGENT,
          Origin: ORIGIN,
        },
      })

      const fail = (error) => {
        if (settled) return
        settled = true
        clearTimeout(timer)
        try { ws.close() } catch { /* 已关闭 */ }
        reject(error)
      }

      const timer = setTimeout(() => fail(new Error('edge-tts: synthesize timeout')), timeoutMs)

      ws.on('open', () => {
        const speechConfig = JSON.stringify({
          context: {
            synthesis: {
              audio: {
                metadataoptions: { sentenceBoundaryEnabled: 'false', wordBoundaryEnabled: 'true' },
                outputFormat: AUDIO_FORMAT,
              },
            },
          },
        })
        const configMessage = `X-Timestamp:${new Date().toUTCString()}\r\nContent-Type:application/json; charset=utf-8\r\nPath:speech.config\r\n\r\n${speechConfig}`
        ws.send(configMessage)

        const ssml = `<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' xml:lang='${escapeXml(language)}'>` +
          `<voice name='${escapeXml(voice)}'><prosody pitch='+0Hz' rate='${formatRate(rate)}' volume='+0%'>${escapeXml(text)}</prosody></voice></speak>`
        const ssmlMessage = `X-RequestId:${randomUUID().replaceAll('-', '')}\r\nContent-Type:application/ssml+xml\r\nX-Timestamp:${new Date().toUTCString()}\r\nPath:ssml\r\n\r\n${ssml}`
        ws.send(ssmlMessage)
      })

      ws.on('message', (raw, isBinary) => {
        if (settled) return
        if (!isBinary) {
          const message = raw.toString('utf8')
          if (message.includes('Path:turn.end')) {
            settled = true
            clearTimeout(timer)
            ws.close()
            if (chunks.length === 0) {
              reject(new Error('edge-tts: no audio returned'))
              return
            }
            const buffer = Buffer.concat(chunks)
            resolve(buffer.buffer.slice(buffer.byteOffset, buffer.byteOffset + buffer.byteLength))
          }
          return
        }
        const separator = 'Path:audio\r\n'
        const index = raw.indexOf(separator)
        if (index >= 0) chunks.push(raw.subarray(index + separator.length))
      })

      ws.on('error', (error) => fail(error))
      ws.on('close', () => {
        if (!settled) fail(new Error('edge-tts: websocket closed before turn.end'))
      })
    })
  }
}
