/**
 * BrowserMicrophoneProvider —— 浏览器麦克风采集（MediaRecorder）。
 *
 * 注意：须在浏览器上下文运行（存在 navigator.mediaDevices / MediaRecorder），
 * 不能在 Node.js 环境执行。此模块不被 voice.ts（Host 端）加载，
 * 由浏览器端（DSH Client / Web 前端）按需 import 并 register。
 *
 * 流程：getUserMedia 授权 → MediaRecorder 持续采集 → 每段产出 AudioInput → onData。
 */

export class BrowserMicrophoneProvider {
  constructor(options = {}) {
    this.id = 'browser-mic'
    this.displayName = 'Browser Microphone (MediaRecorder)'
    /** @type {import('./provider.ts').BrowserMicrophoneOptions} */
    this.options = options
    this.recording = false
    this.recorder = null
    this.stream = null
  }

  async start(options = {}, onData) {
    const mediaDevices = this.options.mediaDevices ?? globalThis.navigator?.mediaDevices
    if (!mediaDevices?.getUserMedia) {
      throw new Error('browser-mic: getUserMedia unavailable (browser context required)')
    }
    const { mimeType = 'audio/webm;codecs=opus', sampleRate, channels } = options

    this.stream = await mediaDevices.getUserMedia({
      audio: {
        ...(sampleRate ? { sampleRate } : {}),
        ...(channels ? { channelCount: channels } : {}),
        echoCancellation: true,
        noiseSuppression: true,
      },
    })

    const MediaRecorderCtor = this.options.MediaRecorder ?? globalThis.MediaRecorder
    if (!MediaRecorderCtor) throw new Error('browser-mic: MediaRecorder unavailable (browser context required)')
    this.recorder = new MediaRecorderCtor(this.stream, { ...(mimeType ? { mimeType } : {}) })

    this.recorder.ondataavailable = (event) => {
      if (!event?.data?.size || typeof onData !== 'function') return
      void event.data.arrayBuffer().then((data) => {
        onData({
          mimeType: this.recorder.mimeType || mimeType,
          data,
          metadata: { source: 'blob', durationMs: options.chunkDurationMs },
        })
      })
    }

    this.recorder.start(options.chunkDurationMs ?? 250)
    this.recording = true
  }

  async stop() {
    if (this.recorder?.state === 'recording') this.recorder.stop()
    this.stream?.getTracks().forEach((track) => track.stop())
    this.recorder = null
    this.stream = null
    this.recording = false
  }

  isRecording() {
    return this.recording
  }
}
