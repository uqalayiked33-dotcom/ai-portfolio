/**
 * NativeMicrophoneRecorder —— 宿主端（Node）原生麦克风录音器。
 *
 * 用 macOS 系统框架 AVFoundation 录音（Swift 脚本 mic_record.swift），完全绕开
 * 浏览器渲染进程的 getUserMedia —— DSH Desktop 主进程只放行 clipboard 权限、
 * 拒绝 media 权限，因此浏览器内无法采集麦克风。宿主端子进程不受该限制。
 *
 * 交互：
 *   start()  → spawn `swift mic_record.swift <tmp>/capture.wav`，等 READY。
 *   stop()   → 写 "stop\n"，Swift 收尾 WAV 头后退出，读回 WAV Buffer。
 *   dispose()→ 兜底 stop + 清理临时目录。
 */
import { spawn } from 'node:child_process'
import { mkdtemp, rm, readFile, appendFile } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import path from 'node:path'

const SWIFT_SCRIPT = new URL('./mic_record.swift', import.meta.url).pathname

// ── 诊断日志（宿主环境内定位错误用；写 /tmp，可随时删除）──────────────
const DIAG_FILE = process.env.DSH_VOICE_DIAG || path.join(tmpdir(), 'dsh-voice-runtime-diag.log')
let diagSeq = 0
function diag(msg) {
  diagSeq += 1
  appendFile(DIAG_FILE, `[${new Date().toISOString()}] #${diagSeq} ${msg}\n`).catch(() => {})
}
diag(`=== NativeMicrophoneRecorder 加载 === script=${SWIFT_SCRIPT}`)

export class NativeMicrophoneRecorder {
  /**
   * @param {object} [options]
   * @param {string}  [options.scriptPath]  Swift 录音脚本绝对路径（默认本目录 mic_record.swift）。
   * @param {number}  [options.maxDurationMs] 单段录音最大时长（默认 60s，兜底避免无限录音）。
   */
  constructor(options = {}) {
    this.scriptPath = options.scriptPath ?? SWIFT_SCRIPT
    this.maxDurationMs = options.maxDurationMs ?? 60_000
    this.proc = null
    this.dir = undefined
    this.outPath = undefined
    this.onError = null
  }

  isRecording() {
    // 关键：swift 到 max-duration 自动退出时不会回调 stop()，proc 对象仍存在
    // 但进程已死 → 必须用 exitCode/signalCode 确认进程仍在跑。
    return !!this.proc && this.proc.exitCode === null && this.proc.signalCode === null
  }

  /**
   * 启动录音。解析时机：Swift 打印 READY。
   * @returns {Promise<{recordingId: string}>}
   */
  start() {
    // 仅在进程仍存活时报错；死掉的 stale 引用视为可重置。
    if (this.proc && this.proc.exitCode === null && this.proc.signalCode === null) {
      throw new Error('native-mic: already recording')
    }
    if (this.proc) {
      // 兜底清理：清掉死掉的 proc 引用与上一轮的临时目录。
      this.proc = null
      this.outPath = undefined
    }
    return mkdtemp(path.join(tmpdir(), 'dsh-voice-mic-'))
      .then((dir) => {
        this.dir = dir
        this.outPath = path.join(dir, 'capture.wav')
        const maxSec = String(Math.max(1, Math.round(this.maxDurationMs / 1000)))
        this.proc = spawn('swift', [this.scriptPath, this.outPath, '--max-duration', maxSec], {
          stdio: ['pipe', 'pipe', 'pipe'],
        })
        diag(`start(): spawn swift pid=${this.proc.pid} script=${this.scriptPath} out=${this.outPath} max=${maxSec}s`)
        this.proc.stderr?.on('data', (d) => {
          const msg = d.toString()
          diag(`start(): swift stderr: ${msg.trim()}`)
          if (this.onError) this.onError(msg)
        })
        return this.#waitReady()
      })
  }

  #waitReady() {
    return new Promise((resolve, reject) => {
      const timeout = setTimeout(() => {
        diag('waitReady(): timeout waiting for READY')
        reject(new Error('native-mic: swift not ready (timeout)'))
      }, 20_000)
      const onStdout = (d) => {
        if (d.toString().includes('READY')) {
          diag('waitReady(): READY 收到')
          cleanup()
          resolve({ recordingId: this.outPath })
        }
      }
      const onExit = (code) => {
        diag(`waitReady(): swift 提前退出 code=${code}`)
        if (!this.stopping) {
          cleanup()
          reject(new Error(`native-mic: swift exited early (code ${code})`))
        }
      }
      const onErr = (d) => {
        const msg = d.toString()
        if (/ERR:/i.test(msg)) {
          diag(`waitReady(): stderr ERR: ${msg.trim()}`)
          cleanup()
          reject(new Error(msg.trim()))
        }
      }
      const cleanup = () => {
        clearTimeout(timeout)
        this.proc?.stdout?.off('data', onStdout)
        this.proc?.off('exit', onExit)
        this.proc?.stderr?.off('data', onErr)
      }
      this.proc.stdout?.on('data', onStdout)
      this.proc.once('exit', onExit)
      this.proc.stderr?.on('data', onErr)
    })
  }

  /**
   * 停止录音并读回 WAV。
   * @returns {Promise<{mimeType: 'audio/wav', data: Buffer} | null>} 未在录音时返回 null。
   */
  stop() {
    if (!this.proc) return Promise.resolve(null)
    this.stopping = true
    diag(`stop(): 写入 stop\\n pid=${this.proc.pid}`)
    // 若 Swift 已因 --max-duration 自行退出，write 会抛 EPIPE，忽略即可。
    try { this.proc.stdin?.write('stop\n') } catch {}
    return new Promise((resolve) => {
      const done = async () => {
        this.stopping = false
        this.proc = null
        try {
          const data = await readFile(this.outPath)
          diag(`stop(): 读回 WAV ${data.byteLength} bytes`)
          resolve({ mimeType: 'audio/wav', data })
        } catch {
          diag('stop(): 读取 WAV 失败')
          resolve(null)
        }
      }
      if (this.proc.exitCode !== null) {
        diag(`stop(): swift 已自行退出 code=${this.proc.exitCode}`)
        void done()
      } else {
        this.proc.once('exit', (code) => {
          diag(`stop(): swift 退出 code=${code}`)
          void done()
        })
        // 兜底：给 Swift 一点收尾时间；仍没退出则强制结束，避免进程残留占着麦克风。
        setTimeout(() => {
          if (this.proc) {
            diag('stop(): 5s 兜底触发，SIGKILL swift')
            this.proc.removeAllListeners('exit')
            try { this.proc.kill('SIGKILL') } catch {}
            void done()
          }
        }, 5000).unref()
      }
    })
  }

  /** 兜底清理（录音中断时调用）。 */
  dispose() {
    const dir = this.dir
    this.dir = undefined
    return Promise.resolve()
      .then(() => this.stop())
      .then(() => (dir ? rm(dir, { recursive: true, force: true }) : undefined))
      .catch(() => {})
  }
}
