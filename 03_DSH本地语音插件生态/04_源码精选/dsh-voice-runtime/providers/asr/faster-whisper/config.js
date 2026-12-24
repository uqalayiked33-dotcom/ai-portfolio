/**
 * FasterWhisperProvider 默认配置。
 *
 * 模型大小（faster-whisper / CTranslate2 int8 量化，下载体积）：
 *   - tiny      ~75MB   极快，中文误差较大
 *   - base      ~140MB  快，中文一般
 *   - small     ~460MB  平衡（默认，中文可用）
 *   - medium    ~1.5GB  较准，慢
 *   - large-v3  ~3.1GB  最准，很慢
 *
 * Mac M1 建议：device=cpu + computeType=int8 + beamSize=1；模型从 small 起步。
 */

export const defaultFasterWhisperConfig = {
  /** 模型名（tiny/base/small/medium/large-v3）或本地模型目录路径 */
  model: 'small',
  /** 识别语言（默认不指定则自动检测）；中文传 'zh' */
  language: undefined,
  /** 推理设备：cpu / cuda */
  device: 'cpu',
  /** CTranslate2 计算精度：int8（推荐） / float16 / float32 */
  computeType: 'int8',
  /** beam 搜索宽度（1 = 贪心解码，最快） */
  beamSize: 1,
  /** Python venv 解释器路径（faster-whisper 安装于此） */
  pythonBin: '~/.cache/dsh-faster-whisper-venv/bin/python',
  /** 本地模型根目录（内含 tiny/base/small/... 子目录，各含 model.bin） */
  modelDir: '~/.cache/dsh-whisper-models',
  /** transcribe.py 脚本路径（默认与 provider 同目录） */
  scriptPath: undefined,
  /** 单次识别超时（毫秒） */
  timeoutMs: 120_000,
}
