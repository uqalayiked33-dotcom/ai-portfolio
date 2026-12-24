/**
 * LocalTTSProvider —— 本地 TTS（macOS `say` 命令）。
 *
 * 无需网络、无需 API Key。使用 macOS 内置的 `say` 命令生成音频。
 *
 * 优点：
 *   - 完全离线可用
 *   - 无需配置
 *   - 支持中英文
 *
 * 缺点：
 *   - 音质一般
 *   - 仅支持 macOS
 *   - 速度较慢
 *
 * 使用：
 *   const localTTS = new LocalTTSProvider()
 *   const audio = await localTTS.synthesize('你好')
 */

import { execFile } from 'node:child_process'
import { promisify } from 'node:util'
import { mkdtemp, writeFile, readFile, rm } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import path from 'node:path'

const execFileAsync = promisify(execFile)

export class LocalTTSProvider {
  constructor(options = {}) {
    this.id = 'local-tts'
    this.displayName = 'Local TTS (macOS say)'
    this.options = options
  }

  /**
   * 合成：text → AudioOutput（audio/wav）
   */
  async synthesize(text, options = {}) {
    if (!text || !text.trim()) {
      throw new Error('local-tts: text is required')
    }

    const voice = options?.voice ?? this.options.voice ?? 'Ting-Ting'
    const rate = options?.rate ?? this.options.rate ?? 200
    const timeoutMs = options?.timeoutMs ?? this.options.timeoutMs ?? 30_000

    const dir = await mkdtemp(path.join(tmpdir(), 'dsh-local-tts-'))
    const outputPath = path.join(dir, 'output.wav')

    try {
      // 使用 macOS say 命令生成 WAV 文件
      // --data-format=LEI16@22050: 输出 16-bit 小端整数 PCM, 22050Hz
      await execFileAsync('say', [
        '-v', voice,
        '-r', String(rate),
        '-o', outputPath,
        '--data-format=LEI16@22050',
        text,
      ], {
        timeout: timeoutMs,
      })

      // 读取生成的音频文件
      const audioData = await readFile(outputPath)

      return {
        mimeType: 'audio/wav',
        data: audioData.buffer.slice(
          audioData.byteOffset,
          audioData.byteOffset + audioData.byteLength
        ),
        metadata: {
          voice,
          rate,
          provider: 'local-tts',
          sampleRate: 22050,
          channels: 1,
        },
      }
    } finally {
      // 清理临时文件
      await rm(dir, { recursive: true, force: true }).catch(() => {})
    }
  }
}
