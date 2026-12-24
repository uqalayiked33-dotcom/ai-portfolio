import type { AudioInput } from '../asr/provider.ts'
import type { VADProvider, VADResult, VADDetectOptions } from './provider.ts'

export declare class MockVADProvider implements VADProvider {
  readonly id: string
  readonly displayName: string
  constructor(options?: { sequence?: boolean[] })
  detect(input: AudioInput, options?: VADDetectOptions): VADResult
}
