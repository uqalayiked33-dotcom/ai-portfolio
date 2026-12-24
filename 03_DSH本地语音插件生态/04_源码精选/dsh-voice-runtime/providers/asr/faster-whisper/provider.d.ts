import type { ASRProvider, ASRResult, ASRTranscribeOptions, AudioInput } from '../provider.ts'

export interface FasterWhisperConfig {
  /** 模型名（tiny/base/small/medium/large-v3）或本地模型目录路径，默认 'small' */
  model?: string
  /** 识别语言（如 'zh'），默认不指定则自动检测 */
  language?: string
  /** 推理设备：cpu / cuda，默认 'cpu' */
  device?: string
  /** CTranslate2 精度：int8 / float16 / float32，默认 'int8' */
  computeType?: string
  /** beam 宽度，默认 1（贪心） */
  beamSize?: number
  /** Python venv 解释器路径（faster-whisper 安装于此） */
  pythonBin?: string
  /** 本地模型根目录（含 tiny/base/small/... 子目录，各含 model.bin） */
  modelDir?: string
  /** transcribe.py 脚本路径 */
  scriptPath?: string
  /** 单次识别超时（毫秒），默认 120000 */
  timeoutMs?: number
}

export declare class FasterWhisperProvider implements ASRProvider {
  readonly id: string
  readonly displayName: string
  constructor(config?: FasterWhisperConfig)
  /** 一次性识别：audio → text（支持 wav/mp3）。第一版不实现 streaming。 */
  transcribe(input: AudioInput, options?: ASRTranscribeOptions): Promise<ASRResult>
}
