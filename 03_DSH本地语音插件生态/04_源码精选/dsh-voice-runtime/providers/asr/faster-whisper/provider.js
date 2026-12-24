/**
 * FasterWhisperProvider —— 真实 ASR（faster-whisper / CTranslate2）。
 *
 * 架构：Node 端负责 AudioInput 物化与进程编排，Python（faster-whisper）负责推理。
 *   AudioInput(wav/mp3) → 写临时文件 → child_process 调 transcribe.py → 解析 JSON → ASRResult
 *
 * 支持：
 *   - wav / mp3（PyAV 自动解码）
 *   - 中文及其它语言（--language；或自动检测）
 *   - 多模型 / 精度（tiny~large-v3，int8 默认）
 * 第一版不实现 streaming（transcribeStream 略）。
 */

import { execFile } from 'node:child_process'
import { promisify } from 'node:util'
import { mkdtemp, rm, writeFile, access } from 'node:fs/promises'
import { tmpdir, homedir } from 'node:os'
import path from 'node:path'
import { defaultFasterWhisperConfig } from './config.js'

const execFileAsync = promisify(execFile)

/** 展开路径开头的 ~ */
function expandHome(p) {
  if (typeof p !== 'string' || p.length === 0) return p
  if (p === '~') return homedir()
  if (p.startsWith('~/')) return path.join(homedir(), p.slice(2))
  return p
}

/** 根据 mimeType 推断扩展名。wav/mp3/webm/ogg（由浏览器 MediaRecorder 产出 webm/opus）。 */
function extFor(input) {
  const mime = String(input?.mimeType ?? '').toLowerCase()
  if (mime.includes('wav')) return '.wav'
  if (mime.includes('webm')) return '.webm'
  if (mime.includes('ogg') || mime.includes('opus')) return '.ogg'
  if (mime.includes('mpeg') || mime.includes('mp3') || mime.includes('audio/mp3')) return '.mp3'
  throw new Error(`faster-whisper: 不支持的音频类型 "${input?.mimeType ?? ''}"（支持 wav/mp3/webm/ogg）`)
}

/** 解析模型：本地 modelDir/<name> 优先，其次原样（本地路径或 HF 名）。 */
async function resolveModel(config) {
  const name = config.model ?? 'small'
  const dir = config.modelDir ? expandHome(config.modelDir) : undefined
  if (dir) {
    const local = path.join(dir, name)
    try {
      await access(path.join(local, 'model.bin'))
      return local
    } catch {
      /* 本地未就绪，回退原样 */
    }
  }
  return name
}

/** 将 AudioInput 物化为临时文件。 */
async function materializeAudio(input) {
  if (!input?.data) throw new Error('faster-whisper: AudioInput.data 为空')
  const ext = extFor(input)
  const dir = await mkdtemp(path.join(tmpdir(), 'dsh-fwhisper-'))
  const filePath = path.join(dir, `audio${ext}`)
  await writeFile(filePath, Buffer.from(input.data))
  return { filePath, cleanup: () => rm(dir, { recursive: true, force: true }) }
}

/** 将 segment 的负对数概率映射为 0..1 置信度。 */
function toConfidence(avgLogprob) {
  const clamped = Math.max(avgLogprob, -10)
  return Math.exp(clamped)
}

export class FasterWhisperProvider {
  constructor(config = {}) {
    this.id = 'faster-whisper'
    this.displayName = 'Faster Whisper (local)'
    this.config = { ...defaultFasterWhisperConfig, ...config }
    this.config.pythonBin = expandHome(this.config.pythonBin)
    if (this.config.modelDir) this.config.modelDir = expandHome(this.config.modelDir)
  }

  /** 一次性识别：audio → text（wav/mp3）。 */
  async transcribe(input, options = {}) {
    const config = this.config
    const model = await resolveModel(config)
    const scriptPath =
      config.scriptPath ??
      new URL('./transcribe.py', import.meta.url).pathname

    const args = [
      scriptPath,
      '--file',
      '',
      '--model',
      model,
      '--device',
      options.device ?? config.device,
      '--compute-type',
      options.computeType ?? config.computeType,
      '--beam-size',
      String(options.beamSize ?? config.beamSize),
    ]
    const language = options.language ?? config.language
    if (language) args.push('--language', language)

    const { filePath, cleanup } = await materializeAudio(input)
    args[2] = filePath
    try {
      let stdout
      try {
        const result = await execFileAsync(config.pythonBin, args, {
          maxBuffer: 16 * 1024 * 1024,
          timeout: options.timeoutMs ?? config.timeoutMs,
        })
        stdout = result.stdout
      } catch (error) {
        const stderr = error.stderr ? String(error.stderr).trim() : ''
        const detail = stderr || String(error.message)
        throw new Error(`faster-whisper: 推理失败（${detail}）`)
      }
      const parsed = JSON.parse(stdout)
      if (parsed.error) throw new Error(`faster-whisper: ${parsed.error}`)
      return this.normalize(parsed, model)
    } finally {
      await cleanup()
    }
  }

  /** 规整为 ASRResult 形状：{ text, confidence, segments, meta }。 */
  normalize(raw, model) {
    return {
      text: raw.text ?? '',
      confidence: typeof raw.confidence === 'number' ? raw.confidence : undefined,
      segments: Array.isArray(raw.segments)
        ? raw.segments.map((segment) => ({
            startMs: Math.round((segment.start ?? 0) * 1000),
            endMs: Math.round((segment.end ?? 0) * 1000),
            text: segment.text ?? '',
            confidence: typeof segment.confidence === 'number' ? toConfidence(segment.confidence) : undefined,
          }))
        : undefined,
      meta: {
        provider: 'faster-whisper',
        model,
        language: raw.language,
        language_probability: raw.language_probability,
        avg_logprob: raw.meta?.avg_logprob,
        duration: raw.meta?.duration,
      },
    }
  }
}
