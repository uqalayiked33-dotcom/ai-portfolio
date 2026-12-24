// src/recording/recorder.js
// 乐训 recording-upload 录音管线（ES module，浏览器端）
//
// 复用 analysis 的 estimateNoiseFloor 估算环境底噪（仅 import，无副作用）。
import { estimateNoiseFloor } from "../analysis/features.js";
// 职责：getUserMedia 申请麦克风 → MediaRecorder 录制(m4a/opus/webm) →
//        用 AudioContext.decodeAudioData 解码为 WAV/PCM(Float32)，供 analysis 评分。

// 优先选择浏览器支持的录音 MIME（Safari 偏 mp4/m4a，Chrome 偏 webm/opus）。
export function pickRecordingMime() {
  const candidates = [
    "audio/mp4",        // m4a（Safari/iOS 友好）
    "audio/webm;codecs=opus",
    "audio/webm",
    "audio/ogg;codecs=opus",
  ];
  if (typeof MediaRecorder === "undefined") return "";
  for (const c of candidates) {
    if (MediaRecorder.isTypeSupported && MediaRecorder.isTypeSupported(c)) {
      return c;
    }
  }
  return "";
}

export class Recorder {
  /**
   * @param {object} opts
   * @param {MediaStreamConstraints} [opts.constraints] 默认仅音频
   */
  constructor(opts = {}) {
    this.constraints = opts.constraints ?? { audio: true };
    this.stream = null;
    this.mediaRecorder = null;
    this.chunks = [];
    this.mimeType = "";
    this._onStop = null;
  }

  // 申请麦克风权限并打开流；返回实际使用的 MIME 类型。
  async open() {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      throw new Error("当前环境不支持 getUserMedia（需 https 或 localhost）");
    }
    this.stream = await navigator.mediaDevices.getUserMedia(this.constraints);
    this.mimeType = pickRecordingMime();
    return this.mimeType;
  }

  get isRecording() {
    return this.mediaRecorder != null && this.mediaRecorder.state === "recording";
  }

  start() {
    if (!this.stream) throw new Error("请先调用 open() 获取麦克风权限");
    this.chunks = [];
    const options = this.mimeType ? { mimeType: this.mimeType } : undefined;
    this.mediaRecorder = new MediaRecorder(this.stream, options);
    this.mediaRecorder.ondataavailable = (e) => {
      if (e.data && e.data.size > 0) this.chunks.push(e.data);
    };
    this.mediaRecorder.start();
  }

  // 停止并返回录制的 Blob（含 mimeType 标记）。
  stop() {
    return new Promise((resolve, reject) => {
      if (!this.mediaRecorder) {
        reject(new Error("录音未开始"));
        return;
      }
      this.mediaRecorder.onstop = () => {
        const blob = new Blob(this.chunks, { type: this.mimeType || "audio/webm" });
        resolve(blob);
        this.mediaRecorder = null;
      };
      this.mediaRecorder.stop();
    });
  }

  // 释放麦克风。可选 callback 在 stop 后拿到 blob。
  close() {
    if (this.stream) {
      this.stream.getTracks().forEach((t) => t.stop());
      this.stream = null;
    }
  }

  // 环境底噪采样：复用已打开的麦克风流（不重新申请、不关闭），
  // 录 silenceSec 秒静音 → 解码 PCM → 估算底噪 RMS/均值/标准差。
  // 返回的 {rms,mean,std} 供主程序注入特征提取的噪声门限。
  async captureSilence(durationSec = 1.0) {
    if (!this.stream) throw new Error("请先调用 open() 获取麦克风权限");
    this.start();
    await new Promise((resolve) => setTimeout(resolve, Math.max(0, durationSec * 1000)));
    const blob = await this.stop();
    const pcm = await extractPCM(blob);
    return estimateNoiseFloor(pcm);
  }
}

// 将录音 Blob 解码为 PCM：返回 {sampleRate, channelData:Float32Array[]}
// channelData[i] 为第 i 声道的归一化浮点采样（[-1,1]）。
export async function extractPCM(blob, audioContext) {
  if (!blob || blob.size === 0) throw new Error("录音数据为空");
  const AC = audioContext ? null : (window.AudioContext || window.webkitAudioContext);
  const ctx = audioContext ?? new AC();
  try {
    const arrayBuffer = await blob.arrayBuffer();
    // decodeAudioData 需传入 ArrayBuffer 副本（某些浏览器会分离 buffer）。
    const audioBuffer = await ctx.decodeAudioData(arrayBuffer.slice(0));
    const channelData = [];
    for (let ch = 0; ch < audioBuffer.numberOfChannels; ch++) {
      channelData.push(audioBuffer.getChannelData(ch).slice(0));
    }
    return {
      sampleRate: audioBuffer.sampleRate,
      length: audioBuffer.length,
      duration: audioBuffer.duration,
      channelData,
    };
  } finally {
    // 仅当内部创建时才关闭，避免关闭调用方复用的 ctx。
    if (!audioContext && ctx && ctx.close) {
      ctx.close().catch(() => {});
    }
  }
}

// 将 PCM 封装为 WAV（16bit PCM）Blob，便于本地存档/回放。
export function encodeWav(pcm) {
  const numCh = pcm.channelData.length;
  const sampleRate = pcm.sampleRate;
  const numFrames = pcm.channelData[0]?.length ?? 0;
  const bytesPerSample = 2;
  const blockAlign = numCh * bytesPerSample;
  const dataSize = numFrames * blockAlign;
  const buffer = new ArrayBuffer(44 + dataSize);
  const view = new DataView(buffer);

  const writeStr = (offset, s) => {
    for (let i = 0; i < s.length; i++) view.setUint8(offset + i, s.charCodeAt(i));
  };

  writeStr(0, "RIFF");
  view.setUint32(4, 36 + dataSize, true);
  writeStr(8, "WAVE");
  writeStr(12, "fmt ");
  view.setUint32(16, 16, true);            // PCM chunk 大小
  view.setUint16(20, 1, true);             // 音频格式 = PCM
  view.setUint16(22, numCh, true);
  view.setUint32(24, sampleRate, true);
  view.setUint32(28, sampleRate * blockAlign, true); // byte rate
  view.setUint16(32, blockAlign, true);
  view.setUint16(34, 16, true);            // bits per sample
  writeStr(36, "data");
  view.setUint32(40, dataSize, true);

  let offset = 44;
  for (let i = 0; i < numFrames; i++) {
    for (let ch = 0; ch < numCh; ch++) {
      let s = pcm.channelData[ch][i] ?? 0;
      s = Math.max(-1, Math.min(1, s));
      view.setInt16(offset, s < 0 ? s * 0x8000 : s * 0x7fff, true);
      offset += 2;
    }
  }
  return new Blob([buffer], { type: "audio/wav" });
}
